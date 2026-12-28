using Task6.Application.Models;
using Task6.Domain.Entities;

namespace Task6.Application.Abstractions;

public interface IMediaServiceClient
{
    Task<MediaFileResult> RenderPosterAsync(
        string locale,
        ulong seed,
        Movie movie,
        int? seasonNumber = null,
        CancellationToken cancellationToken = default);

    Task<MediaFileResult> RenderTrailerAsync(
        string locale,
        ulong seed,
        Movie movie,
        int? seasonNumber = null,
        CancellationToken cancellationToken = default);

    Task<bool> IsHealthyAsync(CancellationToken cancellationToken = default);
}
