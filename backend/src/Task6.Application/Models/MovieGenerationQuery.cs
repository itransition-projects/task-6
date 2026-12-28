namespace Task6.Application.Models;

public sealed record MovieGenerationQuery(
    string Locale,
    ulong Seed,
    double LikesPerMovie,
    double ReviewsPerMovie,
    int Page,
    int PageSize);