namespace Task6.Domain.Entities;

public sealed record Episode(
    int EpisodeNumber,
    string Title,
    int DurationMinutes);
