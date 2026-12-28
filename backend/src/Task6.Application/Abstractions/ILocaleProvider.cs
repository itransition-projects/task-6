using Task6.Domain.ValueObjects;

namespace Task6.Application.Abstractions;

public interface ILocaleProvider
{
    IReadOnlyList<LocaleInfo> GetAvailableLocales();
    bool IsSupported(string localeCode);
    string NormalizeLocale(string localeCode);
}