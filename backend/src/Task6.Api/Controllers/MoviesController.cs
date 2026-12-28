using Microsoft.AspNetCore.Mvc;
using Task6.Application.Abstractions;
using Task6.Application.Models;

namespace Task6.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public sealed class MoviesController(IMovieService movieService) : ControllerBase
{
    [HttpGet]
    public async Task<ActionResult<MovieBatchResult>> GetBatch(
        [FromQuery] string locale = "en-US",
        [FromQuery] ulong seed = 42,
        [FromQuery] double likes = 3.5,
        [FromQuery] double reviews = 2.0,
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = 20,
        CancellationToken cancellationToken = default)
    {
        var query = new MovieGenerationQuery(locale, seed, likes, reviews, page, pageSize);
        return Ok(await movieService.GetBatchAsync(query, cancellationToken));
    }

    [HttpGet("{index:long}/poster")]
    public async Task<IActionResult> GetPoster(
        long index,
        [FromQuery] string locale = "en-US",
        [FromQuery] ulong seed = 42,
        [FromQuery] int? season = null,
        CancellationToken cancellationToken = default)
    {
        var poster = await movieService.GetPosterAsync(new TrailerRequest(locale, seed, index, season), cancellationToken);
        Response.Headers.CacheControl = "public, max-age=86400, immutable";
        return File(poster.Data, poster.ContentType);
    }

    [HttpGet("{index:long}/trailer")]
    public async Task<IActionResult> GetTrailer(
        long index,
        [FromQuery] string locale = "en-US",
        [FromQuery] ulong seed = 42,
        [FromQuery] int? season = null,
        CancellationToken cancellationToken = default)
    {
        var trailer = await movieService.GetTrailerAsync(new TrailerRequest(locale, seed, index, season), cancellationToken);
        Response.Headers.CacheControl = "public, max-age=86400, immutable";
        return File(trailer.Data, trailer.ContentType, enableRangeProcessing: true);
    }
}
