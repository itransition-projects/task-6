using FluentValidation;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Task6.Application;
using Task6.Application.Abstractions;
using Task6.Application.Exceptions;
using Task6.Application.Models;
using Task6.Domain.Entities;
using Task6.Domain.Enums;
using Task6.Infrastructure;
using Task6.Infrastructure.Generation;
using Task6.Infrastructure.Localization;

namespace Task6.Tests;

public sealed class MediaCatalogAndMovieServiceTests
{
    private sealed class FakeMediaCatalog : IMediaCatalog
    {
        private readonly IReadOnlyList<MediaClipItem> _clips =
        [
            new("clip_action_1", "clips/action/1.mp4", "action", ["action"], 4.0, 854, 480),
            new("clip_action_2", "clips/action/2.mp4", "action", ["action"], 4.0, 854, 480),
            new("clip_action_3", "clips/action/3.mp4", "action", ["action"], 4.0, 854, 480),
            new("clip_drama_1", "clips/drama/1.mp4", "drama", ["drama"], 2.0, 854, 480)
        ];

        private readonly IReadOnlyList<MediaAudioTrackItem> _tracks =
        [
            new("audio_action_1", "audio/action/1.mp3", "action", "Drive", ["action"], 12.0),
            new("audio_drama_1", "audio/drama/1.mp3", "drama", "Rain", ["drama"], 12.0)
        ];

        public Task<int> GetCatalogVersionAsync(CancellationToken cancellationToken = default) =>
            Task.FromResult(1);

        public Task<IReadOnlyList<MediaClipItem>> GetClipsByGenresAsync(
            IReadOnlyList<string> genreIds,
            CancellationToken cancellationToken = default)
        {
            var matched = _clips
                .Where(c => c.Genres.Any(g => genreIds.Contains(g, StringComparer.OrdinalIgnoreCase)))
                .ToList();
            return Task.FromResult<IReadOnlyList<MediaClipItem>>(matched.Count > 0 ? matched : _clips);
        }

        public Task<IReadOnlyList<MediaAudioTrackItem>> GetAudioTracksByGenresAsync(
            IReadOnlyList<string> genreIds,
            CancellationToken cancellationToken = default)
        {
            var matched = _tracks
                .Where(t => t.Genres.Any(g => genreIds.Contains(g, StringComparer.OrdinalIgnoreCase)))
                .ToList();
            return Task.FromResult<IReadOnlyList<MediaAudioTrackItem>>(matched.Count > 0 ? matched : _tracks);
        }

        public Task<MediaClipItem?> FindClipByIdAsync(string clipId, CancellationToken cancellationToken = default) =>
            Task.FromResult(_clips.FirstOrDefault(c => c.Id == clipId));

        public Task<MediaAudioTrackItem?> FindAudioTrackByIdAsync(string trackId, CancellationToken cancellationToken = default) =>
            Task.FromResult(_tracks.FirstOrDefault(t => t.Id == trackId));
    }

    private sealed class FakeMediaServiceClient : IMediaServiceClient
    {
        public Task<MediaFileResult> RenderPosterAsync(
            string locale,
            ulong seed,
            Movie movie,
            int? seasonNumber = null,
            CancellationToken cancellationToken = default) =>
            Task.FromResult(new MediaFileResult("poster"u8.ToArray(), "image/jpeg"));

        public Task<MediaFileResult> RenderTrailerAsync(
            string locale,
            ulong seed,
            Movie movie,
            int? seasonNumber = null,
            CancellationToken cancellationToken = default) =>
            Task.FromResult(new MediaFileResult("trailer"u8.ToArray(), "video/mp4"));

        public Task<bool> IsHealthyAsync(CancellationToken cancellationToken = default) =>
            Task.FromResult(true);
    }

    [Fact]
    public async Task BogusMovieGenerator_UsesRealCatalogIds_Deterministically_AndClampsDuration()
    {
        var localeProvider = new JsonLocaleProvider();
        var titleGenerator = new MarkovTitleGenerator();
        var catalog = new FakeMediaCatalog();
        var generator = new BogusMovieGenerator(localeProvider, titleGenerator, catalog);

        var query = new MovieGenerationQuery("en-US", 123456UL, 2.0, 1.0, Page: 1, PageSize: 5);
        var first = await generator.GenerateBatchAsync(query);
        var second = await generator.GenerateBatchAsync(query);

        var clipDurations = new Dictionary<string, double>
        {
            ["clip_action_1"] = 4.0,
            ["clip_action_2"] = 4.0,
            ["clip_action_3"] = 4.0,
            ["clip_drama_1"] = 2.0
        };
        var validAudioIds = new HashSet<string> { "audio_action_1", "audio_drama_1" };

        for (var i = 0; i < first.Count; i++)
        {
            Assert.Equal(first[i].Trailer.Clips, second[i].Trailer.Clips);
            Assert.Equal(first[i].Trailer.AudioTrackId, second[i].Trailer.AudioTrackId);
            Assert.All(first[i].Trailer.Clips, clip =>
            {
                Assert.True(clipDurations.TryGetValue(clip.ClipId, out var maxDuration));
                Assert.True(clip.StartOffsetSeconds + clip.DurationSeconds <= maxDuration + 1e-6);
            });
            Assert.Contains(first[i].Trailer.AudioTrackId!, validAudioIds);
        }
    }

    [Fact]
    public async Task MovieService_ExecutesRequests_AndValidatesInput()
    {
        var localeProvider = new JsonLocaleProvider();
        var titleGenerator = new MarkovTitleGenerator();
        var catalog = new FakeMediaCatalog();
        var generator = new BogusMovieGenerator(localeProvider, titleGenerator, catalog);

        var services = new ServiceCollection();
        services.AddApplication();
        services.AddSingleton<ILocaleProvider>(localeProvider);
        services.AddSingleton<IMovieGenerator>(generator);
        services.AddSingleton<IMediaServiceClient>(new FakeMediaServiceClient());

        await using var provider = services.BuildServiceProvider(
            new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });
        var movieService = provider.GetRequiredService<IMovieService>();

        var batch = await movieService.GetBatchAsync(new MovieGenerationQuery("en-US", 42UL, 1.0, 1.0, 1, 3));
        Assert.Equal(3, batch.Items.Count);

        var poster = await movieService.GetPosterAsync(new TrailerRequest("en-US", 42UL, 1));
        Assert.Equal("image/jpeg", poster.ContentType);

        var trailer = await movieService.GetTrailerAsync(new TrailerRequest("en-US", 42UL, 1));
        Assert.Equal("video/mp4", trailer.ContentType);

        await Assert.ThrowsAsync<ValidationException>(
            () => movieService.GetPosterAsync(new TrailerRequest("xx-XX", 42UL, 1)));

        await Assert.ThrowsAsync<ValidationException>(
            () => movieService.GetTrailerAsync(new TrailerRequest("en-US", 42UL, 0)));

        await Assert.ThrowsAsync<ValidationException>(
            () => movieService.GetTrailerAsync(new TrailerRequest("en-US", 42UL, 1, Season: 0)));

        var biggerBatch = await movieService.GetBatchAsync(new MovieGenerationQuery("en-US", 42UL, 1.0, 1.0, 1, 20));
        var seriesItem = biggerBatch.Items.First(m => m.Kind == ContentKind.Series);
        var movieItem = biggerBatch.Items.First(m => m.Kind == ContentKind.Movie);

        var seasonPoster = await movieService.GetPosterAsync(new TrailerRequest("en-US", 42UL, seriesItem.Index, Season: 1));
        Assert.Equal("image/jpeg", seasonPoster.ContentType);

        await Assert.ThrowsAsync<ResourceNotFoundException>(
            () => movieService.GetTrailerAsync(new TrailerRequest("en-US", 42UL, movieItem.Index, Season: 1)));

        await Assert.ThrowsAsync<ResourceNotFoundException>(
            () => movieService.GetPosterAsync(new TrailerRequest("en-US", 42UL, seriesItem.Index, Season: seriesItem.Seasons.Count + 1)));

        var maxSeedBatch = new MovieBatchResult([], 1, 20, ulong.MaxValue, "en-US");
        var serialized = System.Text.Json.JsonSerializer.Serialize(maxSeedBatch);
        Assert.Contains($"\"Seed\":\"{ulong.MaxValue}\"", serialized);
    }

    [Fact]
    public async Task ServiceProvider_ApplicationAndInfrastructure_PassesScopeAndBuildValidation()
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string?>
            {
                ["MediaService:Address"] = "http://localhost:50051"
            })
            .Build();

        var services = new ServiceCollection();
        services.AddApplication();
        services.AddInfrastructure(configuration);

        await using var provider = services.BuildServiceProvider(
            new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });

        Assert.NotNull(provider.GetRequiredService<IMovieService>());
        Assert.NotNull(provider.GetRequiredService<IMediaCatalog>());
        Assert.NotNull(provider.GetRequiredService<IMediaServiceClient>());
    }
}
