namespace Task6.Application.Models;

public sealed record MediaClipItem(
    string Id,
    string Key,
    string Theme,
    IReadOnlyList<string> Genres,
    double DurationSeconds,
    int Width,
    int Height);

public sealed record MediaAudioTrackItem(
    string Id,
    string Key,
    string Mood,
    string Title,
    IReadOnlyList<string> Genres,
    double DurationSeconds);

public sealed record MediaFileResult(
    byte[] Data,
    string ContentType);
