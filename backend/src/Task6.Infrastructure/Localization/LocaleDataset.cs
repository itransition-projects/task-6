using Task6.Domain.ValueObjects;

namespace Task6.Infrastructure.Localization;

public sealed record LocaleDataset(
    string Code,
    string DisplayName,
    string BogusLocale,
    IReadOnlyList<Genre> Genres,
    IReadOnlyList<string> Taglines,
    string SeasonLabelFormat,
    string? SeasonPosterTitleFormat = null,
    IReadOnlyList<string>? AgeRatings = null,
    IReadOnlyList<string>? Badges = null,
    IReadOnlyList<string>? DirectorCredits = null,
    IReadOnlyList<string>? Synopses = null,
    ReviewDataset? Reviews = null);
