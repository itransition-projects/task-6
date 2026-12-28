using FluentValidation;
using Task6.Application.Abstractions;
using Task6.Application.Models;

namespace Task6.Application.Validators;

public sealed class TrailerRequestValidator : AbstractValidator<TrailerRequest>
{
    public TrailerRequestValidator(ILocaleProvider localeProvider)
    {
        RuleFor(x => x.Locale)
            .NotEmpty()
            .Must(localeProvider.IsSupported)
            .WithMessage(x => $"Unsupported locale: '{x.Locale}'.");

        RuleFor(x => x.Index)
            .GreaterThanOrEqualTo(1);

        RuleFor(x => x.Season)
            .GreaterThanOrEqualTo(1)
            .When(x => x.Season.HasValue);
    }
}