using FluentValidation;
using Task6.Application.Abstractions;
using Task6.Application.Exceptions;
using Task6.Application.Models;
using Task6.Domain.Entities;
using Task6.Domain.Enums;

namespace Task6.Application.Services;

public sealed class MovieService(
    IMovieGenerator movieGenerator,
    IMediaServiceClient mediaClient,
    ILocaleProvider localeProvider,
    IValidator<MovieGenerationQuery> batchValidator,
    IValidator<TrailerRequest> trailerValidator) : IMovieService
{
    public async Task<MovieBatchResult> GetBatchAsync(
        MovieGenerationQuery query,
        CancellationToken cancellationToken = default)
    {
        await batchValidator.ValidateAndThrowAsync(query, cancellationToken);
        var normalizedLocale = localeProvider.NormalizeLocale(query.Locale);
        var normalizedQuery = query with { Locale = normalizedLocale };
        var items = await movieGenerator.GenerateBatchAsync(normalizedQuery, cancellationToken);
        return new MovieBatchResult(items, normalizedQuery.Page, normalizedQuery.PageSize, normalizedQuery.Seed, normalizedLocale);
    }

    public async Task<MediaFileResult> GetPosterAsync(
        TrailerRequest request,
        CancellationToken cancellationToken = default)
    {
        await trailerValidator.ValidateAndThrowAsync(request, cancellationToken);
        var normalizedLocale = localeProvider.NormalizeLocale(request.Locale);
        var normalizedRequest = request with { Locale = normalizedLocale };
        var movie = await movieGenerator.GenerateCoreAsync(normalizedRequest, cancellationToken);
        EnsureSeasonExistsIfRequested(movie, normalizedRequest.Season);
        return await mediaClient.RenderPosterAsync(
            normalizedLocale,
            normalizedRequest.Seed,
            movie,
            normalizedRequest.Season,
            cancellationToken);
    }

    public async Task<MediaFileResult> GetTrailerAsync(
        TrailerRequest request,
        CancellationToken cancellationToken = default)
    {
        await trailerValidator.ValidateAndThrowAsync(request, cancellationToken);
        var normalizedLocale = localeProvider.NormalizeLocale(request.Locale);
        var normalizedRequest = request with { Locale = normalizedLocale };
        var movie = await movieGenerator.GenerateCoreAsync(normalizedRequest, cancellationToken);
        EnsureSeasonExistsIfRequested(movie, normalizedRequest.Season);
        return await mediaClient.RenderTrailerAsync(
            normalizedLocale,
            normalizedRequest.Seed,
            movie,
            normalizedRequest.Season,
            cancellationToken);
    }

    private static void EnsureSeasonExistsIfRequested(Movie movie, int? seasonNumber)
    {
        if (!seasonNumber.HasValue)
            return;

        if (movie.Kind != ContentKind.Series ||
            movie.Seasons.All(s => s.SeasonNumber != seasonNumber.Value))
        {
            throw new ResourceNotFoundException(
                $"Season {seasonNumber.Value} was not found for item #{movie.Index}.");
        }
    }
}
