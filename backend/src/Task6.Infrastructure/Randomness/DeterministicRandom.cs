using System.Buffers.Binary;
using System.Security.Cryptography;
using System.Text;

namespace Task6.Infrastructure.Randomness;

public sealed class DeterministicRandom(ulong seed)
{
    private const int StackUtf8BufferSize = 256;
    private ulong _state = seed;

    public static DeterministicRandom Create(
        ulong userSeed,
        string locale,
        long movieIndex,
        string stream)
    {
        var input = $"{userSeed:X16}|{locale}|{movieIndex}|{stream}";
        Span<byte> hash = stackalloc byte[32];

        var maxBytes = Encoding.UTF8.GetMaxByteCount(input.Length);
        if (maxBytes <= StackUtf8BufferSize)
        {
            Span<byte> utf8Buffer = stackalloc byte[StackUtf8BufferSize];
            var written = Encoding.UTF8.GetBytes(input.AsSpan(), utf8Buffer);
            SHA256.HashData(utf8Buffer[..written], hash);
        }
        else
        {
            SHA256.HashData(Encoding.UTF8.GetBytes(input), hash);
        }

        var derivedSeed = BinaryPrimitives.ReadUInt64LittleEndian(hash[..8]);
        return new DeterministicRandom(derivedSeed);
    }

    public ulong NextUInt64()
    {
        var z = (_state += 0x9E3779B97F4A7C15UL);
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
        return z ^ (z >> 31);
    }

    public int NextInt() => (int)(NextUInt64() & 0x7FFFFFFFUL);

    public int NextInt(int minInclusive, int maxExclusive)
    {
        if (maxExclusive <= minInclusive)
            return minInclusive;

        var range = (ulong)(maxExclusive - minInclusive);
        return minInclusive + (int)(NextUInt64() % range);
    }

    public double NextDouble() =>
        (NextUInt64() >> 11) * (1.0 / (1UL << 53));

    public double NextDouble(double min, double max) =>
        min + (max - min) * NextDouble();

    public int NextCount(double average)
    {
        var clamped = Math.Clamp(average, 0.0, 10.0);
        var floor = (int)Math.Floor(clamped);
        var fraction = clamped - floor;
        if (fraction <= 0.0)
            return floor;

        return NextDouble() < fraction ? floor + 1 : floor;
    }

    public T Pick<T>(IReadOnlyList<T> items) =>
        items[NextInt(0, items.Count)];
}
