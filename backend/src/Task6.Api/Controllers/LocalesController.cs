using Microsoft.AspNetCore.Mvc;
using Task6.Application.Abstractions;
using Task6.Domain.ValueObjects;

namespace Task6.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public sealed class LocalesController(ILocaleProvider localeProvider) : ControllerBase
{
    [HttpGet]
    public ActionResult<IReadOnlyList<LocaleInfo>> GetAll()
    {
        Response.Headers.CacheControl = "public, max-age=3600";
        return Ok(localeProvider.GetAvailableLocales());
    }
}
