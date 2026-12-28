using System.Text.Json;
using Task6.Infrastructure.Randomness;

namespace Task6.Infrastructure.Generation;

public sealed class MarkovTitleGenerator : ITitleGenerator
{
    private const string EndToken = "__END__";
    private const int MinWords = 2;
    private const int MaxWords = 6;
    private const int MaxAttempts = 25;

    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };

    private readonly Dictionary<string, MarkovTitleModel> _models;

    public MarkovTitleGenerator()
    {
        var localesDir = Path.Combine(AppContext.BaseDirectory, "Resources", "Locales");
        if (!Directory.Exists(localesDir))
            throw new DirectoryNotFoundException($"Locales directory not found: {localesDir}");

        _models = new Dictionary<string, MarkovTitleModel>(StringComparer.OrdinalIgnoreCase);

        foreach (var file in Directory.GetFiles(localesDir, "*.titles.json"))
        {
            var fileName = Path.GetFileName(file);
            var localeCode = fileName[..^".titles.json".Length];
            var json = File.ReadAllText(file);
            var model = JsonSerializer.Deserialize<MarkovTitleModel>(json, JsonOptions)
                ?? throw new InvalidOperationException($"Failed to parse titles model: {file}");

            if (model.Starts.Count > 0)
                _models[localeCode] = model;
        }

        if (_models.Count == 0)
            throw new InvalidOperationException($"No *.titles.json files found in: {localesDir}");
    }

    public string Generate(string localeCode, DeterministicRandom rng)
    {
        if (!_models.TryGetValue(localeCode, out var model))
            throw new KeyNotFoundException($"Title Markov model not found for locale: '{localeCode}'.");

        for (var attempt = 0; attempt < MaxAttempts; attempt++)
        {
            var current = rng.Pick(model.Starts);
            var words = new List<string>(MaxWords) { current };

            while (words.Count < MaxWords)
            {
                if (!model.Transitions.TryGetValue(current, out var nextOptions) || nextOptions.Count == 0)
                    break;

                var next = rng.Pick(nextOptions);
                if (next == EndToken)
                    break;

                words.Add(next);
                current = next;
            }

            if (words.Count >= MinWords)
                return string.Join(' ', words);
        }

        return rng.Pick(model.Starts);
    }
}