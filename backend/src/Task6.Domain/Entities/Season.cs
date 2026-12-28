using Task6.Domain.ValueObjects;

namespace Task6.Domain.Entities;

public sealed record Season(
    int SeasonNumber,
    string Title,
    int Year,
    int EpisodeCount,
    IReadOnlyList<Episode> Episodes,
    TrailerSpec Trailer);
