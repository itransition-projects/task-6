using Task6.Application.Models;

namespace Task6.Application.Abstractions;

public interface IMovieService
{
    Task<MovieBatchResult> GetBatchAsync(
        MovieGenerationQuery query,
        CancellationToken cancellationToken = default);

    Task<MediaFileResult> GetPosterAsync(
        TrailerRequest request,
        CancellationToken cancellationToken = default);

    Task<MediaFileResult> GetTrailerAsync(
        TrailerRequest request,
        CancellationToken cancellationToken = default);
}
