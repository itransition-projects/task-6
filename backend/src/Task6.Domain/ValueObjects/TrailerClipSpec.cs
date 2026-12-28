namespace Task6.Domain.ValueObjects;

public sealed record TrailerClipSpec(
    string ClipId,
    double StartOffsetSeconds,
    double DurationSeconds,
    double PlaybackSpeed,
    double Zoom,
    ColorCorrection ColorCorrection);