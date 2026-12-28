using FluentValidation;
using Task6.Application.Abstractions;
using Task6.Application.Models;

namespace Task6.Application.Validators;

public sealed class MovieGenerationQueryValidator : AbstractValidator<MovieGenerationQuery>
{
    public MovieGenerationQueryValidator(ILocaleProvider localeProvider)
    {
        RuleFor(x => x.Locale)
            .NotEmpty()
            .Must(localeProvider.IsSupported)
            .WithMessage(x => $"Unsupported locale: '{x.Locale}'.");

        RuleFor(x => x.LikesPerMovie)
            .InclusiveBetween(0, 10);

        RuleFor(x => x.ReviewsPerMovie)
            .InclusiveBetween(0, 10);

        RuleFor(x => x.Page)
            .GreaterThanOrEqualTo(1);

        RuleFor(x => x.PageSize)
            .InclusiveBetween(1, 100);
    }
}