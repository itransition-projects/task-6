using FluentValidation;
using Microsoft.Extensions.DependencyInjection;
using Task6.Application.Abstractions;
using Task6.Application.Services;

namespace Task6.Application;

public static class DependencyInjection
{
    public static IServiceCollection AddApplication(this IServiceCollection services)
    {
        services.AddValidatorsFromAssembly(typeof(DependencyInjection).Assembly, ServiceLifetime.Singleton);
        services.AddSingleton<IMovieService, MovieService>();

        return services;
    }
}
