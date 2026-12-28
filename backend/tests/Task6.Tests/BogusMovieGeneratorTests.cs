using System.Text.RegularExpressions;
using Task6.Application.Models;
using Task6.Domain.Enums;
using Task6.Infrastructure.Generation;
using Task6.Infrastructure.Localization;

namespace Task6.Tests;

public sealed class BogusMovieGeneratorTests
{
    private readonly JsonLocaleProvider _localeProvider;
    private readonly MarkovTitleGenerator _titleGenerator;
    private readonly BogusMovieGenerator _generator;

    public BogusMovieGeneratorTests()
    {
        _localeProvider = new JsonLocaleProvider();
        _titleGenerator = new MarkovTitleGenerator();
        _generator = new BogusMovieGenerator(_localeProvider, _titleGenerator);
    }

    [Fact]
    public void LocaleProvider_LoadsEnglishAndRussianFromExternalJson()
    {
        var locales = _localeProvider.GetAvailableLocales();

        Assert.Contains(locales, l => l.Code == "en-US");
        Assert.Contains(locales, l => l.Code == "ru-RU");
        Assert.True(_localeProvider.IsSupported("en-US"));
        Assert.True(_localeProvider.IsSupported("ru-RU"));
        Assert.False(_localeProvider.IsSupported("xx-XX"));
    }

    [Fact]
    public async Task GenerateBatchAsync_IsDeterministic_ForSameParametersAnd48BitSeed()
    {
        const ulong seed48Bit = 281_474_976_710_655UL;
        var query = new MovieGenerationQuery("en-US", seed48Bit, 3.7, 2.4, Page: 1, PageSize: 20);

        var first = await _generator.GenerateBatchAsync(query);
        var second = await _generator.GenerateBatchAsync(query);

        Assert.Equal(20, first.Count);
        for (var i = 0; i < first.Count; i++)
        {
            Assert.Equal(first[i].Index, second[i].Index);
            Assert.Equal(first[i].Title, second[i].Title);
            Assert.Equal(first[i].Actors, second[i].Actors);
            Assert.Equal(first[i].Year, second[i].Year);
            Assert.Equal(first[i].Genres, second[i].Genres);
            Assert.Equal(first[i].Likes, second[i].Likes);
            Assert.Equal(first[i].Reviews, second[i].Reviews);
            Assert.Equal(first[i].Trailer.DurationSeconds, second[i].Trailer.DurationSeconds);
            Assert.Equal(first[i].Trailer.TitleAnimation, second[i].Trailer.TitleAnimation);
            Assert.Equal(first[i].Trailer.Tagline, second[i].Trailer.Tagline);
            Assert.Equal(first[i].Trailer.TransitionType, second[i].Trailer.TransitionType);
            Assert.Equal(first[i].Trailer.Clips, second[i].Trailer.Clips);
        }
    }

    [Fact]
    public async Task GenerateBatchAsync_ChangingSeed_ChangesCoreContent()
    {
        var batch1 = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", 1001UL, 3, 2, 1, 10));
        var batch2 = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", 1002UL, 3, 2, 1, 10));

        Assert.NotEqual(batch1.Select(m => m.Title), batch2.Select(m => m.Title));
        Assert.NotEqual(batch1.SelectMany(m => m.Actors), batch2.SelectMany(m => m.Actors));
    }

    [Fact]
    public async Task GenerateBatchAsync_ChangingLikes_OnlyChangesLikesCount()
    {
        var baseBatch = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", 999_888_777_666UL, 0.0, 3.0, 1, 15));
        var likedBatch = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", 999_888_777_666UL, 8.5, 3.0, 1, 15));

        for (var i = 0; i < baseBatch.Count; i++)
        {
            Assert.Equal(0, baseBatch[i].Likes);
            Assert.InRange(likedBatch[i].Likes, 8, 9);

            Assert.Equal(baseBatch[i].Title, likedBatch[i].Title);
            Assert.Equal(baseBatch[i].Actors, likedBatch[i].Actors);
            Assert.Equal(baseBatch[i].Year, likedBatch[i].Year);
            Assert.Equal(baseBatch[i].Genres, likedBatch[i].Genres);
            Assert.Equal(baseBatch[i].Reviews, likedBatch[i].Reviews);
            Assert.Equal(baseBatch[i].Trailer.Clips, likedBatch[i].Trailer.Clips);
        }
    }

    [Fact]
    public async Task GenerateBatchAsync_ChangingReviews_OnlyAddsOrRemovesReviews_AndKeepsCoreIntact()
    {
        var fewerReviews = await _generator.GenerateBatchAsync(new MovieGenerationQuery("ru-RU", 777_666_555_444UL, 4.0, 2.0, 1, 15));
        var moreReviews = await _generator.GenerateBatchAsync(new MovieGenerationQuery("ru-RU", 777_666_555_444UL, 4.0, 5.0, 1, 15));

        for (var i = 0; i < fewerReviews.Count; i++)
        {
            Assert.Equal(2, fewerReviews[i].Reviews.Count);
            Assert.Equal(5, moreReviews[i].Reviews.Count);

            Assert.Equal(fewerReviews[i].Reviews[0], moreReviews[i].Reviews[0]);
            Assert.Equal(fewerReviews[i].Reviews[1], moreReviews[i].Reviews[1]);

            Assert.Equal(fewerReviews[i].Title, moreReviews[i].Title);
            Assert.Equal(fewerReviews[i].Actors, moreReviews[i].Actors);
            Assert.Equal(fewerReviews[i].Year, moreReviews[i].Year);
            Assert.Equal(fewerReviews[i].Genres, moreReviews[i].Genres);
            Assert.Equal(fewerReviews[i].Likes, moreReviews[i].Likes);
            Assert.Equal(fewerReviews[i].Trailer.Clips, moreReviews[i].Trailer.Clips);
        }
    }

    [Fact]
    public async Task GenerateCoreAsync_MatchesBatchMovieCoreExactly()
    {
        const ulong seed = 555_444_333_222_111UL;
        var batch = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", seed, 6.2, 4.1, Page: 3, PageSize: 20));
        var target = batch[7];

        var core = await _generator.GenerateCoreAsync(new TrailerRequest("en-US", seed, target.Index));

        Assert.Equal(48, core.Index);
        Assert.Equal(target.Title, core.Title);
        Assert.Equal(target.Actors, core.Actors);
        Assert.Equal(target.Year, core.Year);
        Assert.Equal(target.Genres, core.Genres);
        Assert.Equal(target.Trailer.Tagline, core.Trailer.Tagline);
        Assert.Equal(target.Trailer.Clips, core.Trailer.Clips);
    }

    [Theory]
    [InlineData(0.0, 0, 0, 0.0, 0.0)]
    [InlineData(10.0, 10, 10, 10.0, 10.0)]
    [InlineData(0.5, 0, 1, 0.42, 0.58)]
    [InlineData(3.7, 3, 4, 3.60, 3.80)]
    public async Task GenerateBatchAsync_ProbabilisticLikesAndReviews_MatchExpectedAverage(
        double average,
        int minExpected,
        int maxExpected,
        double minMean,
        double maxMean)
    {
        var allLikes = new List<int>(1000);
        var allReviews = new List<int>(1000);

        for (var page = 1; page <= 10; page++)
        {
            var batch = await _generator.GenerateBatchAsync(
                new MovieGenerationQuery("en-US", 42_000_000_000_001UL, average, average, page, 100));

            foreach (var movie in batch)
            {
                Assert.InRange(movie.Likes, minExpected, maxExpected);
                Assert.InRange(movie.Reviews.Count, minExpected, maxExpected);
                allLikes.Add(movie.Likes);
                allReviews.Add(movie.Reviews.Count);
            }
        }

        Assert.InRange(allLikes.Average(), minMean, maxMean);
        Assert.InRange(allReviews.Average(), minMean, maxMean);
    }

    [Fact]
    public async Task GenerateBatchAsync_SupportsArbitraryHighPageNumbers_WithSequentialIndices()
    {
        var batch = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", 42UL, 2, 1, Page: 1000, PageSize: 20));

        Assert.Equal(20, batch.Count);
        Assert.Equal(19_981, batch[0].Index);
        Assert.Equal(20_000, batch[^1].Index);
    }

    [Fact]
    public async Task GenerateBatchAsync_RussianLocale_ProducesCyrillicDataWithoutLoremIpsum()
    {
        var cyrillic = new Regex("[А-Яа-яЁё]");
        var batch = await _generator.GenerateBatchAsync(new MovieGenerationQuery("ru-RU", 123_456_789_012UL, 5, 3, 1, 15));

        foreach (var movie in batch)
        {
            Assert.Matches(cyrillic, movie.Title);
            Assert.All(movie.Actors, actor => Assert.Matches(cyrillic, actor));
            Assert.All(movie.Genres, genre => Assert.Matches(cyrillic, genre.Name));
            Assert.Matches(cyrillic, movie.Trailer.Tagline);
            Assert.All(movie.Reviews, r =>
            {
                Assert.Matches(cyrillic, r.Author);
                Assert.Matches(cyrillic, r.Text);
                Assert.DoesNotContain("lorem ipsum", r.Text, StringComparison.OrdinalIgnoreCase);
            });
        }
    }

    [Fact]
    public async Task GenerateBatchAsync_EnglishLocale_ProducesValidDataWithoutLoremIpsum()
    {
        var batch = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", 123_456_789_012UL, 5, 3, 1, 15));

        foreach (var movie in batch)
        {
            Assert.False(string.IsNullOrWhiteSpace(movie.Title));
            Assert.NotEmpty(movie.Actors);
            Assert.NotEmpty(movie.Genres);
            Assert.InRange(movie.Year, 1975, 2026);
            Assert.InRange(movie.Trailer.Clips.Count, 2, 3);
            Assert.Equal(13.0, movie.Trailer.DurationSeconds);
            Assert.InRange(movie.RuntimeMinutes, 82, 178);
            Assert.False(string.IsNullOrWhiteSpace(movie.AgeRating));
            Assert.False(string.IsNullOrWhiteSpace(movie.Director));
            Assert.False(string.IsNullOrWhiteSpace(movie.DirectorCredit));
            Assert.DoesNotContain("{director}", movie.DirectorCredit, StringComparison.Ordinal);
            Assert.DoesNotContain("{prevMovie}", movie.DirectorCredit, StringComparison.Ordinal);
            Assert.False(string.IsNullOrWhiteSpace(movie.Synopsis));
            Assert.DoesNotContain("{title}", movie.Synopsis, StringComparison.Ordinal);
            Assert.DoesNotContain("{actor}", movie.Synopsis, StringComparison.Ordinal);
            Assert.DoesNotContain("{director}", movie.Synopsis, StringComparison.Ordinal);
            Assert.All(movie.Reviews, r =>
            {
                Assert.False(string.IsNullOrWhiteSpace(r.Text));
                Assert.False(string.IsNullOrWhiteSpace(r.Company));
                Assert.DoesNotContain("lorem ipsum", r.Text, StringComparison.OrdinalIgnoreCase);
                Assert.DoesNotContain("{title}", r.Text, StringComparison.Ordinal);
                Assert.DoesNotContain("{actor}", r.Text, StringComparison.Ordinal);
                Assert.DoesNotContain("{year}", r.Text, StringComparison.Ordinal);
                Assert.DoesNotContain("{genre}", r.Text, StringComparison.Ordinal);
            });
        }
    }

    [Fact]
    public async Task GenerateBatch_RussianLocale_SubstitutesAllPlaceholders()
    {
        var batch = await _generator.GenerateBatchAsync(new MovieGenerationQuery("ru-RU", 987_654_321_012UL, 5, 5, 1, 10));

        foreach (var movie in batch)
        {
            Assert.All(movie.Reviews, r =>
            {
                Assert.False(string.IsNullOrWhiteSpace(r.Text));
                Assert.DoesNotContain("{title}", r.Text, StringComparison.Ordinal);
                Assert.DoesNotContain("{actor}", r.Text, StringComparison.Ordinal);
                Assert.DoesNotContain("{year}", r.Text, StringComparison.Ordinal);
                Assert.DoesNotContain("{genre}", r.Text, StringComparison.Ordinal);
            });
        }
    }

    [Fact]
    public async Task GenerateBatchAsync_GeneratesDeterministicSeriesWithLocalizedSeasonsAndEpisodes()
    {
        var query = new MovieGenerationQuery("ru-RU", 42UL, 3.0, 2.0, Page: 1, PageSize: 30);
        var first = await _generator.GenerateBatchAsync(query);
        var second = await _generator.GenerateBatchAsync(query);

        var seriesList = first.Where(m => m.Kind == ContentKind.Series).ToList();
        var moviesList = first.Where(m => m.Kind == ContentKind.Movie).ToList();

        Assert.NotEmpty(seriesList);
        Assert.NotEmpty(moviesList);
        Assert.All(moviesList, m => Assert.Empty(m.Seasons));

        var cyrillic = new Regex("[А-Яа-яЁё]");
        for (var i = 0; i < first.Count; i++)
        {
            Assert.Equal(first[i].Kind, second[i].Kind);
            Assert.Equal(first[i].Seasons.Count, second[i].Seasons.Count);

            for (var s = 0; s < first[i].Seasons.Count; s++)
            {
                var season1 = first[i].Seasons[s];
                var season2 = second[i].Seasons[s];

                Assert.Equal(s + 1, season1.SeasonNumber);
                Assert.Equal(season1.Title, season2.Title);
                Assert.Equal(season1.Year, season2.Year);
                Assert.Equal(season1.Episodes, season2.Episodes);
                Assert.Equal(season1.Trailer.Clips, season2.Trailer.Clips);
                Assert.Matches(cyrillic, season1.Title);
                Assert.InRange(season1.EpisodeCount, 6, 12);
                Assert.Equal(season1.EpisodeCount, season1.Episodes.Count);
                Assert.InRange(season1.Year, first[i].Year, 2026);
                Assert.All(season1.Episodes, ep =>
                {
                    Assert.Matches(cyrillic, ep.Title);
                    Assert.InRange(ep.DurationMinutes, 38, 62);
                });
            }
        }
    }

    [Fact]
    public async Task GenerateBatchAsync_ChangingLikesOrReviews_DoesNotAlterSeriesOrSeasons()
    {
        var batchA = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", 777_123_456UL, 0.5, 0.5, 1, 20));
        var batchB = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", 777_123_456UL, 9.5, 8.5, 1, 20));

        for (var i = 0; i < batchA.Count; i++)
        {
            Assert.Equal(batchA[i].Kind, batchB[i].Kind);
            Assert.Equal(batchA[i].Seasons.Count, batchB[i].Seasons.Count);
            for (var s = 0; s < batchA[i].Seasons.Count; s++)
            {
                Assert.Equal(batchA[i].Seasons[s].Title, batchB[i].Seasons[s].Title);
                Assert.Equal(batchA[i].Seasons[s].Episodes, batchB[i].Seasons[s].Episodes);
                Assert.Equal(batchA[i].Seasons[s].Trailer.Clips, batchB[i].Seasons[s].Trailer.Clips);
            }
            Assert.Equal(batchA[i].RuntimeMinutes, batchB[i].RuntimeMinutes);
            Assert.Equal(batchA[i].AgeRating, batchB[i].AgeRating);
            Assert.Equal(batchA[i].Badge, batchB[i].Badge);
            Assert.Equal(batchA[i].Director, batchB[i].Director);
            Assert.Equal(batchA[i].DirectorCredit, batchB[i].DirectorCredit);
            Assert.Equal(batchA[i].Synopsis, batchB[i].Synopsis);
            Assert.Equal(batchA[i].Trailer.LayoutStyle, batchB[i].Trailer.LayoutStyle);
        }
    }

    [Fact]
    public async Task GenerateBatchAsync_ProducesVariedBadgesRatingsAndLayoutStyles()
    {
        var batch = await _generator.GenerateBatchAsync(new MovieGenerationQuery("en-US", 42UL, 2.0, 1.0, 1, 50));

        Assert.Contains(batch, m => m.Badge is not null);
        Assert.Contains(batch, m => m.Badge is null);
        Assert.True(batch.Select(m => m.AgeRating).Distinct().Count() >= 3);
        Assert.True(batch.Select(m => m.RuntimeMinutes).Distinct().Count() >= 10);
        Assert.Equal(3, batch.Select(m => m.Trailer.LayoutStyle).Distinct().Count());
    }
}
