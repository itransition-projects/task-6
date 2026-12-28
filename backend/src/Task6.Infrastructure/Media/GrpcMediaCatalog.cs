using Grpc.Core;
using Task6.Application.Abstractions;
using Task6.Application.Models;
using Task6.Contracts.Media.V1;

namespace Task6.Infrastructure.Media;

public sealed class GrpcMediaCatalog(
    MediaService.MediaServiceClient grpcClient,
    MediaServiceOptions mediaOptions) : IMediaCatalog, IDisposable
{
    private readonly SemaphoreSlim _lock = new(1, 1);
    private readonly TimeSpan _cacheTtl = TimeSpan.FromMinutes(Math.Max(0, mediaOptions.CatalogCacheMinutes));
    private CatalogCache? _cache;

    public async Task<int> GetCatalogVersionAsync(CancellationToken cancellationToken = default)
    {
        var cache = await EnsureLoadedAsync(cancellationToken);
        return cache.Version;
    }

    public async Task<IReadOnlyList<MediaClipItem>> GetClipsByGenresAsync(
        IReadOnlyList<string> genreIds,
        CancellationToken cancellationToken = default)
    {
        var cache = await EnsureLoadedAsync(cancellationToken);
        var matched = SelectByGenres(cache.ClipsByGenre, c => c.Id, genreIds);
        return matched.Count > 0 ? matched : cache.Clips;
    }

    public async Task<IReadOnlyList<MediaAudioTrackItem>> GetAudioTracksByGenresAsync(
        IReadOnlyList<string> genreIds,
        CancellationToken cancellationToken = default)
    {
        var cache = await EnsureLoadedAsync(cancellationToken);
        var matched = SelectByGenres(cache.AudioByGenre, t => t.Id, genreIds);
        return matched.Count > 0 ? matched : cache.AudioTracks;
    }

    public async Task<MediaClipItem?> FindClipByIdAsync(
        string clipId,
        CancellationToken cancellationToken = default)
    {
        var cache = await EnsureLoadedAsync(cancellationToken);
        return cache.ClipsById.GetValueOrDefault(clipId);
    }

    public async Task<MediaAudioTrackItem?> FindAudioTrackByIdAsync(
        string trackId,
        CancellationToken cancellationToken = default)
    {
        var cache = await EnsureLoadedAsync(cancellationToken);
        return cache.AudioById.GetValueOrDefault(trackId);
    }

    public void Dispose()
    {
        _lock.Dispose();
    }

    private bool IsFresh(CatalogCache? cache) =>
        cache is not null &&
        _cacheTtl > TimeSpan.Zero &&
        DateTimeOffset.UtcNow - cache.LoadedAtUtc < _cacheTtl;

    private async Task<CatalogCache> EnsureLoadedAsync(CancellationToken cancellationToken)
    {
        var current = Volatile.Read(ref _cache);
        if (IsFresh(current))
            return current!;

        await _lock.WaitAsync(cancellationToken);
        try
        {
            current = _cache;
            if (IsFresh(current))
                return current!;

            GetCatalogResponse response;
            try
            {
                response = await grpcClient.GetCatalogAsync(
                    new GetCatalogRequest(),
                    deadline: DateTime.UtcNow.AddSeconds(Math.Max(1, mediaOptions.CatalogTimeoutSeconds)),
                    cancellationToken: cancellationToken);
            }
            catch (RpcException ex) when (ex.StatusCode == StatusCode.Cancelled && cancellationToken.IsCancellationRequested)
            {
                throw new OperationCanceledException("The catalog request was cancelled.", ex, cancellationToken);
            }
            catch (RpcException ex)
            {
                throw GrpcExceptionTranslator.Translate(ex);
            }

            var clips = response.Clips
                .Select(c => new MediaClipItem(
                    c.Id,
                    c.Key,
                    c.Theme,
                    c.Genres.Select(g => g.ToLowerInvariant()).OrderBy(g => g, StringComparer.Ordinal).ToList(),
                    c.DurationSeconds,
                    c.Width,
                    c.Height))
                .OrderBy(c => c.Id, StringComparer.Ordinal)
                .ToList();

            var tracks = response.AudioTracks
                .Select(t => new MediaAudioTrackItem(
                    t.Id,
                    t.Key,
                    t.Mood,
                    t.Title,
                    t.Genres.Select(g => g.ToLowerInvariant()).OrderBy(g => g, StringComparer.Ordinal).ToList(),
                    t.DurationSeconds))
                .OrderBy(t => t.Id, StringComparer.Ordinal)
                .ToList();

            var refreshed = new CatalogCache(
                LoadedAtUtc: DateTimeOffset.UtcNow,
                Version: response.Version,
                Clips: clips,
                AudioTracks: tracks,
                ClipsById: clips.ToDictionary(c => c.Id, StringComparer.Ordinal),
                AudioById: tracks.ToDictionary(t => t.Id, StringComparer.Ordinal),
                ClipsByGenre: BuildGenreIndex(clips, c => c.Genres),
                AudioByGenre: BuildGenreIndex(tracks, t => t.Genres));

            Volatile.Write(ref _cache, refreshed);
            return refreshed;
        }
        finally
        {
            _lock.Release();
        }
    }

    private static IReadOnlyDictionary<string, IReadOnlyList<T>> BuildGenreIndex<T>(
        IReadOnlyList<T> sortedItems,
        Func<T, IReadOnlyList<string>> genresSelector)
    {
        var index = new Dictionary<string, List<T>>(StringComparer.OrdinalIgnoreCase);

        foreach (var item in sortedItems)
        {
            foreach (var genre in genresSelector(item))
            {
                if (!index.TryGetValue(genre, out var bucket))
                {
                    bucket = [];
                    index[genre] = bucket;
                }

                if (bucket.Count == 0 || !ReferenceEquals(bucket[^1], item))
                    bucket.Add(item);
            }
        }

        return index.ToDictionary(
            kvp => kvp.Key,
            kvp => (IReadOnlyList<T>)kvp.Value,
            StringComparer.OrdinalIgnoreCase);
    }

    private static IReadOnlyList<T> SelectByGenres<T>(
        IReadOnlyDictionary<string, IReadOnlyList<T>> genreIndex,
        Func<T, string> idSelector,
        IReadOnlyList<string> targetGenres)
    {
        if (targetGenres.Count == 0)
            return [];

        if (targetGenres.Count == 1)
            return genreIndex.TryGetValue(targetGenres[0], out var single) ? single : [];

        var seenIds = new HashSet<string>(StringComparer.Ordinal);
        var result = new List<T>();

        foreach (var genre in targetGenres)
        {
            if (!genreIndex.TryGetValue(genre, out var bucket))
                continue;

            foreach (var item in bucket)
            {
                if (seenIds.Add(idSelector(item)))
                    result.Add(item);
            }
        }

        result.Sort((a, b) => string.CompareOrdinal(idSelector(a), idSelector(b)));
        return result;
    }

    private sealed record CatalogCache(
        DateTimeOffset LoadedAtUtc,
        int Version,
        IReadOnlyList<MediaClipItem> Clips,
        IReadOnlyList<MediaAudioTrackItem> AudioTracks,
        IReadOnlyDictionary<string, MediaClipItem> ClipsById,
        IReadOnlyDictionary<string, MediaAudioTrackItem> AudioById,
        IReadOnlyDictionary<string, IReadOnlyList<MediaClipItem>> ClipsByGenre,
        IReadOnlyDictionary<string, IReadOnlyList<MediaAudioTrackItem>> AudioByGenre);
}
