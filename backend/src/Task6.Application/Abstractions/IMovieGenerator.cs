using Task6.Application.Models;
using Task6.Domain.Entities;

namespace Task6.Application.Abstractions;

public interface IMovieGenerator
{
    Task<IReadOnlyList<Movie>> GenerateBatchAsync(
        MovieGenerationQuery query,
        CancellationToken cancellationToken = default);

    Task<Movie> GenerateCoreAsync(
        TrailerRequest request,
        CancellationToken cancellationToken = default);
}