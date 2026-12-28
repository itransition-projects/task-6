namespace Task6.Domain.Entities;

public sealed record Review(
    string Author,
    string Text,
    int Rating,
    string? Company = null);