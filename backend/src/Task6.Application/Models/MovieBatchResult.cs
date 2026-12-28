using System.Text.Json.Serialization;
using Task6.Domain.Entities;

namespace Task6.Application.Models;

public sealed record MovieBatchResult(
    IReadOnlyList<Movie> Items,
    int Page,
    int PageSize,
    [property: JsonNumberHandling(JsonNumberHandling.WriteAsString | JsonNumberHandling.AllowReadingFromString)]
    ulong Seed,
    string Locale);