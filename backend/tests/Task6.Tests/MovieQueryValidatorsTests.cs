using Task6.Application.Models;
using Task6.Application.Validators;
using Task6.Infrastructure.Localization;

namespace Task6.Tests;

public sealed class MovieQueryValidatorsTests
{
    private readonly MovieGenerationQueryValidator _batchValidator;
    private readonly TrailerRequestValidator _trailerValidator;

    public MovieQueryValidatorsTests()
    {
        var localeProvider = new JsonLocaleProvider();
        _batchValidator = new MovieGenerationQueryValidator(localeProvider);
        _trailerValidator = new TrailerRequestValidator(localeProvider);
    }

    [Fact]
    public void MovieGenerationQueryValidator_ValidQuery_Passes()
    {
        var query = new MovieGenerationQuery("en-US", 123456789012345UL, 3.7, 2.5, 1, 20);
        var result = _batchValidator.Validate(query);
        Assert.True(result.IsValid);
    }

    [Theory]
    [InlineData("fr-FR", 3.0, 2.0, 1, 20)]
    [InlineData("en-US", -0.1, 2.0, 1, 20)]
    [InlineData("en-US", 10.1, 2.0, 1, 20)]
    [InlineData("en-US", 3.0, -1.0, 1, 20)]
    [InlineData("en-US", 3.0, 11.0, 1, 20)]
    [InlineData("en-US", 3.0, 2.0, 0, 20)]
    [InlineData("en-US", 3.0, 2.0, 1, 0)]
    [InlineData("en-US", 3.0, 2.0, 1, 101)]
    public void MovieGenerationQueryValidator_InvalidQuery_Fails(
        string locale,
        double likes,
        double reviews,
        int page,
        int pageSize)
    {
        var query = new MovieGenerationQuery(locale, 42UL, likes, reviews, page, pageSize);
        var result = _batchValidator.Validate(query);
        Assert.False(result.IsValid);
    }

    [Fact]
    public void TrailerRequestValidator_ValidatesLocaleAndIndex()
    {
        Assert.True(_trailerValidator.Validate(new TrailerRequest("ru-RU", 42UL, 1)).IsValid);
        Assert.False(_trailerValidator.Validate(new TrailerRequest("ru-RU", 42UL, 0)).IsValid);
        Assert.False(_trailerValidator.Validate(new TrailerRequest("unknown", 42UL, 1)).IsValid);
    }
}
