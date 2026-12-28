namespace Task6.Infrastructure.Localization;

public interface ILocaleDatasetProvider
{
    LocaleDataset GetDataset(string localeCode);
}
