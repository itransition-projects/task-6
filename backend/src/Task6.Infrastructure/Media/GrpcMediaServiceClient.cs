using Grpc.Core;
using Task6.Application.Abstractions;
using Task6.Application.Exceptions;
using Task6.Application.Models;
using Task6.Contracts.Media.V1;
using Task6.Domain.Entities;
using Task6.Infrastructure.Localization;
using DomainTrailerClipSpec = Task6.Domain.ValueObjects.TrailerClipSpec;
using DomainTrailerSpec = Task6.Domain.ValueObjects.TrailerSpec;
using ProtoTrailerClipSpec = Task6.Contracts.Media.V1.TrailerClipSpec;

namespace Task6.Infrastructure.Media;

public sealed class GrpcMediaServiceClient(
    MediaService.MediaServiceClient grpcClient,
    IMediaCatalog mediaCatalog,
    MediaServiceOptions mediaOptions,
    ILocaleDatasetProvider localeDatasetProvider) : IMediaServiceClient
{
    public async Task<MediaFileResult> RenderPosterAsync(
        string locale,
        ulong seed,
        Movie movie,
        int? seasonNumber = null,
        CancellationToken cancellationToken = default)
    {
        var (season, trailer) = ResolveTargetTrailer(movie, seasonNumber);

        if (trailer.Clips.Count == 0)
        {
            throw new MediaServiceException(
                MediaServiceErrorKind.InvalidRequest,
                "Movie trailer must contain at least one clip.");
        }

        var catalogVersion = await mediaCatalog.GetCatalogVersionAsync(cancellationToken);
        var primaryClip = await MapClipAsync(trailer.Clips[0], cancellationToken);
        var seasonPosterTitle = FormatSeasonPosterTitle(locale, movie, season);
        var request = new RenderPosterRequest
        {
            Movie = MediaProtoMapper.MapMovie(locale, seed, catalogVersion, movie, season, seasonPosterTitle, isPoster: true),
            PrimaryClip = primaryClip
        };

        try
        {
            var response = await grpcClient.RenderPosterAsync(
                request,
                deadline: DateTime.UtcNow.AddSeconds(Math.Max(1, mediaOptions.PosterTimeoutSeconds)),
                cancellationToken: cancellationToken);

            return new MediaFileResult(response.Data.ToByteArray(), response.ContentType);
        }
        catch (RpcException ex) when (ex.StatusCode == StatusCode.Cancelled && cancellationToken.IsCancellationRequested)
        {
            throw new OperationCanceledException("The poster request was cancelled.", ex, cancellationToken);
        }
        catch (RpcException ex)
        {
            throw GrpcExceptionTranslator.Translate(ex);
        }
    }

    public async Task<MediaFileResult> RenderTrailerAsync(
        string locale,
        ulong seed,
        Movie movie,
        int? seasonNumber = null,
        CancellationToken cancellationToken = default)
    {
        var (season, trailer) = ResolveTargetTrailer(movie, seasonNumber);

        if (trailer.Clips.Count == 0)
        {
            throw new MediaServiceException(
                MediaServiceErrorKind.InvalidRequest,
                "Movie trailer must contain at least one clip.");
        }

        var catalogVersion = await mediaCatalog.GetCatalogVersionAsync(cancellationToken);
        var seasonPosterTitle = FormatSeasonPosterTitle(locale, movie, season);
        var request = new RenderTrailerRequest
        {
            Movie = MediaProtoMapper.MapMovie(locale, seed, catalogVersion, movie, season, seasonPosterTitle),
            DurationSeconds = trailer.DurationSeconds,
            TitleAnimation = MediaProtoMapper.MapAnimation(trailer.TitleAnimation),
            TransitionType = MediaProtoMapper.MapTransition(trailer.TransitionType),
            LayoutStyle = MediaProtoMapper.MapLayoutStyle(trailer.LayoutStyle),
            AudioTrackId = trailer.AudioTrackId ?? string.Empty,
            AudioTrackKey = await ResolveAudioKeyAsync(trailer.AudioTrackId, cancellationToken)
        };

        foreach (var clip in trailer.Clips)
            request.Clips.Add(await MapClipAsync(clip, cancellationToken));

        try
        {
            using var call = grpcClient.RenderTrailer(
                request,
                deadline: DateTime.UtcNow.AddSeconds(Math.Max(1, mediaOptions.TrailerTimeoutSeconds)),
                cancellationToken: cancellationToken);

            using var buffer = new MemoryStream();
            var contentType = "video/mp4";

            await foreach (var chunk in call.ResponseStream.ReadAllAsync(cancellationToken))
            {
                if (!string.IsNullOrEmpty(chunk.ContentType))
                    contentType = chunk.ContentType;

                if (!chunk.Data.IsEmpty)
                    chunk.Data.WriteTo(buffer);
            }

            var data = buffer.TryGetBuffer(out var segment) &&
                       segment.Offset == 0 &&
                       segment.Count == segment.Array!.Length
                ? segment.Array
                : buffer.ToArray();

            return new MediaFileResult(data, contentType);
        }
        catch (RpcException ex) when (ex.StatusCode == StatusCode.Cancelled && cancellationToken.IsCancellationRequested)
        {
            throw new OperationCanceledException("The trailer request was cancelled.", ex, cancellationToken);
        }
        catch (RpcException ex)
        {
            throw GrpcExceptionTranslator.Translate(ex);
        }
    }

    public async Task<bool> IsHealthyAsync(CancellationToken cancellationToken = default)
    {
        try
        {
            var response = await grpcClient.HealthAsync(
                new HealthRequest(),
                deadline: DateTime.UtcNow.AddSeconds(Math.Max(1, mediaOptions.HealthTimeoutSeconds)),
                cancellationToken: cancellationToken);

            return string.Equals(response.Status, "ok", StringComparison.OrdinalIgnoreCase);
        }
        catch (RpcException ex) when (ex.StatusCode == StatusCode.Cancelled && cancellationToken.IsCancellationRequested)
        {
            throw new OperationCanceledException("The health check was cancelled.", ex, cancellationToken);
        }
        catch (RpcException)
        {
            return false;
        }
    }

    private static (Season? Season, DomainTrailerSpec Trailer) ResolveTargetTrailer(
        Movie movie,
        int? seasonNumber)
    {
        if (!seasonNumber.HasValue)
            return (null, movie.Trailer);

        var season = movie.Seasons.FirstOrDefault(s => s.SeasonNumber == seasonNumber.Value);
        if (season is null)
        {
            throw new MediaServiceException(
                MediaServiceErrorKind.NotFound,
                $"Season {seasonNumber.Value} was not found for item #{movie.Index}.");
        }

        return (season, season.Trailer);
    }

    private string? FormatSeasonPosterTitle(string locale, Movie movie, Season? season)
    {
        if (season is null)
            return null;

        var dataset = localeDatasetProvider.GetDataset(locale);
        if (string.IsNullOrWhiteSpace(dataset.SeasonPosterTitleFormat))
            return null;

        return dataset.SeasonPosterTitleFormat
            .Replace("{title}", movie.Title, StringComparison.Ordinal)
            .Replace("{number}", season.SeasonNumber.ToString(), StringComparison.Ordinal);
    }

    private async Task<string> ResolveAudioKeyAsync(string? audioTrackId, CancellationToken ct)
    {
        if (string.IsNullOrWhiteSpace(audioTrackId))
            return string.Empty;

        var track = await mediaCatalog.FindAudioTrackByIdAsync(audioTrackId, ct);
        return track?.Key ?? string.Empty;
    }

    private async Task<ProtoTrailerClipSpec> MapClipAsync(DomainTrailerClipSpec clip, CancellationToken ct)
    {
        var resolved = await mediaCatalog.FindClipByIdAsync(clip.ClipId, ct);
        if (resolved is null || string.IsNullOrWhiteSpace(resolved.Key))
        {
            throw new MediaServiceException(
                MediaServiceErrorKind.NotFound,
                $"Media clip '{clip.ClipId}' was not found in the catalog.");
        }

        return MediaProtoMapper.MapClip(clip, resolved.Key);
    }
}
