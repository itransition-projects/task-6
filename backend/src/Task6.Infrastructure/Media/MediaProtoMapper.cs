using System.Globalization;
using Task6.Contracts.Media.V1;
using Task6.Domain.Entities;
using DomainColorCorrection = Task6.Domain.ValueObjects.ColorCorrection;
using DomainTitleAnimation = Task6.Domain.Enums.TitleAnimation;
using DomainTrailerClipSpec = Task6.Domain.ValueObjects.TrailerClipSpec;
using DomainTrailerLayoutStyle = Task6.Domain.Enums.TrailerLayoutStyle;
using DomainTransitionType = Task6.Domain.Enums.TransitionType;
using ProtoColorCorrection = Task6.Contracts.Media.V1.ColorCorrection;
using ProtoTitleAnimation = Task6.Contracts.Media.V1.TitleAnimation;
using ProtoTrailerClipSpec = Task6.Contracts.Media.V1.TrailerClipSpec;
using ProtoTrailerLayoutStyle = Task6.Contracts.Media.V1.TrailerLayoutStyle;
using ProtoTransitionType = Task6.Contracts.Media.V1.TransitionType;

namespace Task6.Infrastructure.Media;

internal static class MediaProtoMapper
{
    public static MovieMetadata MapMovie(
        string locale,
        ulong seed,
        int catalogVersion,
        Movie movie,
        Season? season = null,
        string? seasonPosterTitle = null,
        bool isPoster = false)
    {
        var trailer = season?.Trailer ?? movie.Trailer;
        var cacheSuffix = season is not null ? $":s{season.SeasonNumber}" : string.Empty;
        var durationKey = trailer.DurationSeconds.ToString("0.0", CultureInfo.InvariantCulture);
        var title = season is not null
            ? (seasonPosterTitle ?? $"{movie.Title} — {season.Title}")
            : movie.Title;
        var year = season?.Year ?? movie.Year;
        var cacheKey = isPoster
            ? $"v8:c{catalogVersion}:poster:{locale}:{seed}:{movie.Index}{cacheSuffix}"
            : $"v8:c{catalogVersion}:d{durationKey}:l{(int)trailer.LayoutStyle}:{locale}:{seed}:{movie.Index}{cacheSuffix}";

        var metadata = new MovieMetadata
        {
            CacheKey = cacheKey,
            Locale = locale,
            Seed = seed.ToString(),
            Index = movie.Index,
            Title = title,
            Year = year,
            Tagline = trailer.Tagline,
            FeaturedActor = trailer.FeaturedActor,
            DirectorCredit = movie.DirectorCredit,
            AgeRating = movie.AgeRating,
            Badge = movie.Badge ?? string.Empty
        };
        metadata.Genres.AddRange(movie.Genres.Select(g => g.Name));
        return metadata;
    }

    public static ProtoTrailerClipSpec MapClip(DomainTrailerClipSpec clip, string clipKey) => new()
    {
        ClipId = clip.ClipId,
        ClipKey = clipKey,
        StartOffsetSeconds = clip.StartOffsetSeconds,
        DurationSeconds = clip.DurationSeconds,
        PlaybackSpeed = clip.PlaybackSpeed,
        Zoom = clip.Zoom,
        ColorCorrection = MapColor(clip.ColorCorrection)
    };

    public static ProtoColorCorrection MapColor(DomainColorCorrection color) => new()
    {
        Brightness = color.Brightness,
        Contrast = color.Contrast,
        Saturation = color.Saturation
    };

    public static ProtoTitleAnimation MapAnimation(DomainTitleAnimation value) => value switch
    {
        DomainTitleAnimation.FadeZoom => ProtoTitleAnimation.FadeZoom,
        DomainTitleAnimation.SlideUp => ProtoTitleAnimation.SlideUp,
        DomainTitleAnimation.Glitch => ProtoTitleAnimation.Glitch,
        DomainTitleAnimation.KineticSplit => ProtoTitleAnimation.KineticSplit,
        DomainTitleAnimation.Typewriter => ProtoTitleAnimation.Typewriter,
        _ => throw new ArgumentOutOfRangeException(nameof(value), value, "Unsupported title animation.")
    };

    public static ProtoTransitionType MapTransition(DomainTransitionType value) => value switch
    {
        DomainTransitionType.Fade => ProtoTransitionType.Fade,
        DomainTransitionType.Dissolve => ProtoTransitionType.Dissolve,
        DomainTransitionType.WipeLeft => ProtoTransitionType.WipeLeft,
        DomainTransitionType.WipeRight => ProtoTransitionType.WipeRight,
        DomainTransitionType.CircleOpen => ProtoTransitionType.CircleOpen,
        _ => throw new ArgumentOutOfRangeException(nameof(value), value, "Unsupported transition type.")
    };

    public static ProtoTrailerLayoutStyle MapLayoutStyle(DomainTrailerLayoutStyle value) => value switch
    {
        DomainTrailerLayoutStyle.CardsOnly => ProtoTrailerLayoutStyle.CardsOnly,
        DomainTrailerLayoutStyle.VideoOverlays => ProtoTrailerLayoutStyle.VideoOverlays,
        DomainTrailerLayoutStyle.Hybrid => ProtoTrailerLayoutStyle.Hybrid,
        _ => throw new ArgumentOutOfRangeException(nameof(value), value, "Unsupported trailer layout style.")
    };
}
