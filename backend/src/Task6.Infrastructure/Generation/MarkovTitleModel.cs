namespace Task6.Infrastructure.Generation;

public sealed record MarkovTitleModel(
    IReadOnlyList<string> Starts,
    IReadOnlyDictionary<string, IReadOnlyList<string>> Transitions);