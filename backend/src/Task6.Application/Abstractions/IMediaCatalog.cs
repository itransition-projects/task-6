using Task6.Application.Models;

namespace Task6.Application.Abstractions;

public interface IMediaCatalog
{
    Task<int> GetCatalogVersionAsync(CancellationToken cancellationToken = default);

    Task<IReadOnlyList<MediaClipItem>> GetClipsByGenresAsync(
        IReadOnlyList<string> genreIds,
        CancellationToken cancellationToken = default);

    Task<IReadOnlyList<MediaAudioTrackItem>> GetAudioTracksByGenresAsync(
        IReadOnlyList<string> genreIds,
        CancellationToken cancellationToken = default);

    Task<MediaClipItem?> FindClipByIdAsync(
        string clipId,
        CancellationToken cancellationToken = default);

    Task<MediaAudioTrackItem?> FindAudioTrackByIdAsync(
        string trackId,
        CancellationToken cancellationToken = default);
}
