using System.Text.Json;
using Task6.Application.Abstractions;
using Task6.Domain.ValueObjects;

namespace Task6.Infrastructure.Localization;

public sealed class JsonLocaleProvider : ILocaleProvider, ILocaleDatasetProvider
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };

    private readonly Dictionary<string, LocaleDataset> _datasets;
    private readonly IReadOnlyList<LocaleInfo> _locales;

    public JsonLocaleProvider()
    {
        var localesDir = Path.Combine(AppContext.BaseDirectory, "Resources", "Locales");
        if (!Directory.Exists(localesDir))
            throw new DirectoryNotFoundException($"Locales directory not found: {localesDir}");

        _datasets = new Dictionary<string, LocaleDataset>(StringComparer.OrdinalIgnoreCase);

        var mainFiles = Directory.GetFiles(localesDir, "*.json")
            .Where(f =>
                !f.EndsWith(".reviews.json", StringComparison.OrdinalIgnoreCase) &&
                !f.EndsWith(".titles.json", StringComparison.OrdinalIgnoreCase))
            .OrderBy(f => f, StringComparer.Ordinal);

        foreach (var file in mainFiles)
        {
            var json = File.ReadAllText(file);
            var dataset = JsonSerializer.Deserialize<LocaleDataset>(json, JsonOptions)
                ?? throw new InvalidOperationException($"Failed to parse locale file: {file}");

            var reviewsPath = Path.Combine(localesDir, $"{dataset.Code}.reviews.json");
            if (File.Exists(reviewsPath))
            {
                var reviewsJson = File.ReadAllText(reviewsPath);
                var reviews = JsonSerializer.Deserialize<ReviewDataset>(reviewsJson, JsonOptions)
                    ?? throw new InvalidOperationException($"Failed to parse reviews file: {reviewsPath}");
                dataset = dataset with { Reviews = reviews };
            }

            _datasets[dataset.Code] = dataset;
        }

        if (_datasets.Count == 0)
            throw new InvalidOperationException($"No locale JSON files found in: {localesDir}");

        _locales = _datasets.Values
            .Select(d => new LocaleInfo(d.Code, d.DisplayName))
            .ToList();
    }

    public IReadOnlyList<LocaleInfo> GetAvailableLocales() => _locales;

    public bool IsSupported(string localeCode) =>
        !string.IsNullOrWhiteSpace(localeCode) && _datasets.ContainsKey(localeCode);

    public string NormalizeLocale(string localeCode) =>
        _datasets.TryGetValue(localeCode, out var dataset) ? dataset.Code : localeCode;

    public LocaleDataset GetDataset(string localeCode)
    {
        if (_datasets.TryGetValue(localeCode, out var dataset))
            return dataset;

        throw new KeyNotFoundException($"Unsupported locale: '{localeCode}'.");
    }
}