namespace Task6.Application.Models;

public sealed record TrailerRequest(
    string Locale,
    ulong Seed,
    long Index,
    int? Season = null);