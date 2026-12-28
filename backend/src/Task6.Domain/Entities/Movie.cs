using Task6.Domain.Enums;
using Task6.Domain.ValueObjects;

namespace Task6.Domain.Entities;

public sealed record Movie(
    long Index,
    string Title,
    IReadOnlyList<string> Actors,
    int Year,
    IReadOnlyList<Genre> Genres,
    int Likes,
    IReadOnlyList<Review> Reviews,
    TrailerSpec Trailer,
    ContentKind Kind,
    IReadOnlyList<Season> Seasons);