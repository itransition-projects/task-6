using Task6.Infrastructure.Randomness;

namespace Task6.Infrastructure.Generation;

public interface ITitleGenerator
{
    string Generate(string localeCode, DeterministicRandom rng);
}
