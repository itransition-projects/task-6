namespace Task6.Domain.ValueObjects;

public sealed record ColorCorrection(
    double Brightness,
    double Contrast,
    double Saturation);