using Task6.Domain.Enums;

namespace Task6.Domain.ValueObjects;

public sealed record TrailerSpec(
    double DurationSeconds,
    TitleAnimation TitleAnimation,
    string Tagline,
    string FeaturedActor,
    TransitionType TransitionType,
    string? AudioTrackId,
    IReadOnlyList<TrailerClipSpec> Clips,
    TrailerLayoutStyle LayoutStyle = TrailerLayoutStyle.Hybrid);