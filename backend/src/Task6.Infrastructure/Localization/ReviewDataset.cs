namespace Task6.Infrastructure.Localization;

public sealed record ReviewDataset(
    IReadOnlyList<string> Positive,
    IReadOnlyList<string> Neutral,
    IReadOnlyList<string> Negative);