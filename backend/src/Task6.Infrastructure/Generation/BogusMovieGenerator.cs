using Bogus;
using Bogus.DataSets;
using Task6.Application.Abstractions;
using Task6.Application.Models;
using Task6.Domain.Entities;
using Task6.Domain.Enums;
using Task6.Domain.ValueObjects;
using Task6.Infrastructure.Localization;
using Task6.Infrastructure.Randomness;

namespace Task6.Infrastructure.Generation;

public sealed class BogusMovieGenerator(
    ILocaleDatasetProvider localeProvider,
    ITitleGenerator titleGenerator,
    IMediaCatalog? mediaCatalog = null) : IMovieGenerator
{
    private static readonly TitleAnimation[] TitleAnimations =
        Enum.GetValues<TitleAnimation>();

    private static readonly TransitionType[] TransitionTypes =
        Enum.GetValues<TransitionType>();

    private static readonly TrailerLayoutStyle[] TrailerLayoutStyles =
        Enum.GetValues<TrailerLayoutStyle>();

    public async Task<IReadOnlyList<Movie>> GenerateBatchAsync(
        MovieGenerationQuery query,
        CancellationToken cancellationToken = default)
    {
        var dataset = localeProvider.GetDataset(query.Locale);
        var locale = dataset.Code;
        var nameGenerator = new Name(dataset.BogusLocale);
        var companyGenerator = new Company(dataset.BogusLocale);
        var startIndex = (long)(query.Page - 1) * query.PageSize + 1;
        var movies = new List<Movie>(query.PageSize);

        for (var i = 0; i < query.PageSize; i++)
        {
            cancellationToken.ThrowIfCancellationRequested();
            var movieIndex = startIndex + i;
            var likes = GenerateLikes(query.Seed, locale, movieIndex, query.LikesPerMovie);
            var movie = await GenerateMovieInternalAsync(
                dataset,
                query.Seed,
                locale,
                movieIndex,
                likes,
                query.ReviewsPerMovie,
                nameGenerator,
                companyGenerator,
                cancellationToken);
            movies.Add(movie);
        }

        return movies;
    }

    public Task<Movie> GenerateCoreAsync(
        TrailerRequest request,
        CancellationToken cancellationToken = default)
    {
        var dataset = localeProvider.GetDataset(request.Locale);
        return GenerateMovieInternalAsync(
            dataset,
            request.Seed,
            dataset.Code,
            request.Index,
            likes: 0,
            averageReviews: 0,
            new Name(dataset.BogusLocale),
            new Company(dataset.BogusLocale),
            cancellationToken);
    }

    private async Task<Movie> GenerateMovieInternalAsync(
        LocaleDataset dataset,
        ulong seed,
        string locale,
        long movieIndex,
        int likes,
        double averageReviews,
        Name nameGenerator,
        Company companyGenerator,
        CancellationToken cancellationToken)
    {
        var coreRng = DeterministicRandom.Create(seed, locale, movieIndex, "core");
        nameGenerator.Random = new Randomizer(coreRng.NextInt());

        var title = titleGenerator.Generate(locale, coreRng);
        var actorCount = coreRng.NextInt(2, 5);
        var actors = new List<string>(actorCount);
        for (var i = 0; i < actorCount; i++)
            actors.Add(nameGenerator.FullName());

        var year = coreRng.NextInt(1975, 2027);
        var genres = PickGenres(dataset.Genres, coreRng);
        var reviews = averageReviews > 0
            ? GenerateReviews(dataset, seed, locale, movieIndex, averageReviews, title, actors, year, genres, nameGenerator, companyGenerator)
            : [];

        IReadOnlyList<MediaClipItem> clipPool = [];
        IReadOnlyList<MediaAudioTrackItem> audioPool = [];
        if (mediaCatalog is not null)
        {
            var genreIds = genres.Select(g => g.Id).ToList();
            clipPool = await mediaCatalog.GetClipsByGenresAsync(genreIds, cancellationToken);
            audioPool = await mediaCatalog.GetAudioTracksByGenresAsync(genreIds, cancellationToken);
        }

        var trailer = GenerateTrailerSpec(
            dataset,
            seed,
            locale,
            movieIndex,
            actors[0],
            clipPool,
            audioPool,
            "trailer");

        var (kind, seasons) = GenerateSeriesData(
            dataset,
            seed,
            locale,
            movieIndex,
            year,
            actors,
            clipPool,
            audioPool,
            cancellationToken);

        var (runtimeMinutes, ageRating, badge, director, directorCredit, synopsis) =
            GenerateMetadata(dataset, seed, locale, movieIndex, title, actors, year, genres, nameGenerator);

        return new Movie(
            movieIndex,
            title,
            actors,
            year,
            genres,
            likes,
            reviews,
            trailer,
            kind,
            seasons,
            runtimeMinutes,
            ageRating,
            badge,
            director,
            directorCredit,
            synopsis);
    }

    private (
        int RuntimeMinutes,
        string AgeRating,
        string? Badge,
        string Director,
        string DirectorCredit,
        string Synopsis) GenerateMetadata(
        LocaleDataset dataset,
        ulong seed,
        string locale,
        long movieIndex,
        string title,
        IReadOnlyList<string> actors,
        int year,
        IReadOnlyList<Genre> genres,
        Name nameGenerator)
    {
        var metaRng = DeterministicRandom.Create(seed, locale, movieIndex, "metadata");
        var runtimeMinutes = metaRng.NextInt(82, 179);
        var ageRating = dataset.AgeRatings is { Count: > 0 }
            ? metaRng.Pick(dataset.AgeRatings)
            : string.Empty;
        var badge = metaRng.NextDouble() < 0.40 && dataset.Badges is { Count: > 0 }
            ? metaRng.Pick(dataset.Badges)
            : null;

        nameGenerator.Random = new Randomizer(metaRng.NextInt());
        var director = nameGenerator.FullName();
        var prevMovie = titleGenerator.Generate(locale, metaRng);
        var directorCredit = dataset.DirectorCredits is { Count: > 0 }
            ? metaRng.Pick(dataset.DirectorCredits)
                .Replace("{director}", director, StringComparison.Ordinal)
                .Replace("{prevMovie}", prevMovie, StringComparison.Ordinal)
            : director;

        var primaryActor = actors.Count > 0 ? actors[0] : string.Empty;
        var primaryGenre = genres.Count > 0 ? genres[0].Name : string.Empty;
        var synopsis = dataset.Synopses is { Count: > 0 }
            ? metaRng.Pick(dataset.Synopses)
                .Replace("{title}", title, StringComparison.Ordinal)
                .Replace("{actor}", primaryActor, StringComparison.Ordinal)
                .Replace("{director}", director, StringComparison.Ordinal)
                .Replace("{genre}", primaryGenre, StringComparison.Ordinal)
                .Replace("{year}", year.ToString(), StringComparison.Ordinal)
            : string.Empty;

        return (runtimeMinutes, ageRating, badge, director, directorCredit, synopsis);
    }

    private (ContentKind Kind, IReadOnlyList<Season> Seasons) GenerateSeriesData(
        LocaleDataset dataset,
        ulong seed,
        string locale,
        long movieIndex,
        int startYear,
        IReadOnlyList<string> actors,
        IReadOnlyList<MediaClipItem> clipPool,
        IReadOnlyList<MediaAudioTrackItem> audioPool,
        CancellationToken cancellationToken)
    {
        var seriesRng = DeterministicRandom.Create(seed, locale, movieIndex, "series");
        const double seriesProbability = 0.30;
        if (seriesRng.NextDouble() >= seriesProbability)
            return (ContentKind.Movie, []);

        var maxSeasons = Math.Clamp(2026 - startYear + 1, 1, 6);
        var seasonCount = seriesRng.NextInt(1, maxSeasons + 1);
        var seasons = new List<Season>(seasonCount);

        for (var s = 1; s <= seasonCount; s++)
        {
            cancellationToken.ThrowIfCancellationRequested();
            var seasonRng = DeterministicRandom.Create(seed, locale, movieIndex, $"season-{s}");
            var seasonYear = startYear + (s - 1);
            var episodeCount = seasonRng.NextInt(6, 13);
            var episodes = new List<Episode>(episodeCount);

            for (var e = 1; e <= episodeCount; e++)
            {
                var episodeTitle = titleGenerator.Generate(locale, seasonRng);
                var durationMinutes = seasonRng.NextInt(38, 63);
                episodes.Add(new Episode(e, episodeTitle, durationMinutes));
            }

            var seasonTitle = dataset.SeasonLabelFormat
                .Replace("{number}", s.ToString(), StringComparison.Ordinal);
            var featuredActor = actors.Count > 0 ? seasonRng.Pick(actors) : string.Empty;
            var seasonTrailer = GenerateTrailerSpec(
                dataset,
                seed,
                locale,
                movieIndex,
                featuredActor,
                clipPool,
                audioPool,
                $"season-{s}-trailer");

            seasons.Add(new Season(s, seasonTitle, seasonYear, episodeCount, episodes, seasonTrailer));
        }

        return (ContentKind.Series, seasons);
    }

    private static IReadOnlyList<Genre> PickGenres(IReadOnlyList<Genre> availableGenres, DeterministicRandom rng)
    {
        var genreCount = rng.NextInt(1, Math.Min(4, availableGenres.Count + 1));
        var genres = new List<Genre>(genreCount);
        var usedGenreIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        while (genres.Count < genreCount)
        {
            var candidate = rng.Pick(availableGenres);
            if (usedGenreIds.Add(candidate.Id))
                genres.Add(candidate);
        }

        return genres;
    }

    private static int GenerateLikes(ulong seed, string locale, long movieIndex, double averageLikes)
    {
        var likesRng = DeterministicRandom.Create(seed, locale, movieIndex, "likes");
        return likesRng.NextCount(averageLikes);
    }

    private static IReadOnlyList<Review> GenerateReviews(
        LocaleDataset dataset,
        ulong seed,
        string locale,
        long movieIndex,
        double averageReviews,
        string title,
        IReadOnlyList<string> actors,
        int year,
        IReadOnlyList<Genre> genres,
        Name nameGenerator,
        Company companyGenerator)
    {
        var countRng = DeterministicRandom.Create(seed, locale, movieIndex, "reviews-count");
        var reviewCount = countRng.NextCount(averageReviews);
        if (reviewCount == 0 || dataset.Reviews is null)
            return [];

        var reviews = new List<Review>(reviewCount);
        var primaryGenre = genres.Count > 0 ? genres[0].Name : string.Empty;
        var yearText = year.ToString();

        for (var r = 0; r < reviewCount; r++)
        {
            var reviewRng = DeterministicRandom.Create(seed, locale, movieIndex, $"review-{r}");
            nameGenerator.Random = new Randomizer(reviewRng.NextInt());
            var author = nameGenerator.FullName();

            companyGenerator.Random = new Randomizer(reviewRng.NextInt());
            var company = companyGenerator.CompanyName();
            var rating = reviewRng.NextInt(1, 6);

            var pool = rating switch
            {
                <= 2 when dataset.Reviews.Negative.Count > 0 => dataset.Reviews.Negative,
                3 when dataset.Reviews.Neutral.Count > 0 => dataset.Reviews.Neutral,
                _ when dataset.Reviews.Positive.Count > 0 => dataset.Reviews.Positive,
                _ => dataset.Reviews.Negative
            };

            var template = reviewRng.Pick(pool);
            var featuredActor = actors.Count > 0 ? reviewRng.Pick(actors) : string.Empty;
            var text = template
                .Replace("{title}", title, StringComparison.Ordinal)
                .Replace("{actor}", featuredActor, StringComparison.Ordinal)
                .Replace("{year}", yearText, StringComparison.Ordinal)
                .Replace("{genre}", primaryGenre, StringComparison.Ordinal);

            reviews.Add(new Review(author, text, rating, company));
        }

        return reviews;
    }

    private static TrailerSpec GenerateTrailerSpec(
        LocaleDataset dataset,
        ulong seed,
        string locale,
        long movieIndex,
        string featuredActor,
        IReadOnlyList<MediaClipItem> clipPool,
        IReadOnlyList<MediaAudioTrackItem> audioPool,
        string stream)
    {
        var rng = DeterministicRandom.Create(seed, locale, movieIndex, stream);
        const int clipCount = 3;
        var clips = new List<TrailerClipSpec>(clipCount);

        var usedClipIds = new HashSet<string>(StringComparer.Ordinal);

        for (var c = 0; c < clipCount; c++)
        {
            var color = new ColorCorrection(
                Brightness: Math.Round(rng.NextDouble(-0.15, 0.15), 2),
                Contrast: Math.Round(rng.NextDouble(0.85, 1.30), 2),
                Saturation: Math.Round(rng.NextDouble(0.75, 1.40), 2));

            MediaClipItem? selectedClip = null;
            string clipId;
            if (clipPool.Count > 0)
            {
                selectedClip = PickClip(clipPool, usedClipIds, rng);
                clipId = selectedClip.Id;
            }
            else
            {
                clipId = $"clip_{rng.NextInt(1, 501):D3}";
            }

            var startOffset = Math.Round(rng.NextDouble(0.0, 0.55), 2);
            var clipDuration = Math.Round(rng.NextDouble(2.4, 3.0), 2);
            var playbackSpeed = Math.Round(rng.NextDouble(0.85, 1.12), 2);
            var zoom = Math.Round(rng.NextDouble(1.0, 1.25), 2);

            if (selectedClip is { DurationSeconds: > 0 } && startOffset + clipDuration > selectedClip.DurationSeconds)
            {
                if (clipDuration >= selectedClip.DurationSeconds)
                {
                    startOffset = 0.0;
                    clipDuration = Math.Round(selectedClip.DurationSeconds, 2);
                }
                else
                {
                    startOffset = Math.Round(selectedClip.DurationSeconds - clipDuration, 2);
                }
            }

            clips.Add(new TrailerClipSpec(
                ClipId: clipId,
                StartOffsetSeconds: startOffset,
                DurationSeconds: clipDuration,
                PlaybackSpeed: playbackSpeed,
                Zoom: zoom,
                ColorCorrection: color));
        }

        const double duration = 13.0;
        var titleAnimation = rng.Pick(TitleAnimations);
        var tagline = rng.Pick(dataset.Taglines);
        var transition = rng.Pick(TransitionTypes);
        var layoutStyle = rng.Pick(TrailerLayoutStyles);
        var audioTrackId = audioPool.Count > 0
            ? rng.Pick(audioPool).Id
            : $"audio_{rng.NextInt(1, 21):D2}";

        return new TrailerSpec(
            duration,
            titleAnimation,
            tagline,
            featuredActor,
            transition,
            audioTrackId,
            clips,
            layoutStyle);
    }

    private static MediaClipItem PickClip(
        IReadOnlyList<MediaClipItem> clipPool,
        HashSet<string> usedClipIds,
        DeterministicRandom rng)
    {
        if (usedClipIds.Count >= clipPool.Count)
            return rng.Pick(clipPool);

        for (var attempt = 0; attempt < 16; attempt++)
        {
            var candidate = rng.Pick(clipPool);
            if (usedClipIds.Add(candidate.Id))
                return candidate;
        }

        var remaining = clipPool.First(c => !usedClipIds.Contains(c.Id));
        usedClipIds.Add(remaining.Id);
        return remaining;
    }
}
