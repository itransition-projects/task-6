namespace Task6.Infrastructure.Media;

public sealed class MediaServiceOptions
{
    public const string SectionName = "MediaService";

    public string Address { get; init; } = "http://localhost:50051";
    public int CatalogCacheMinutes { get; init; } = 5;
    public int CatalogTimeoutSeconds { get; init; } = 10;
    public int PosterTimeoutSeconds { get; init; } = 30;
    public int TrailerTimeoutSeconds { get; init; } = 120;
    public int HealthTimeoutSeconds { get; init; } = 5;
    public int MaxReceiveMessageSizeBytes { get; init; } = 16 * 1024 * 1024;
}
