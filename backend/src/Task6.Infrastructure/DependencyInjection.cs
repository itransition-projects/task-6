using Grpc.Core;
using Grpc.Net.Client;
using Grpc.Net.Client.Configuration;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Task6.Application.Abstractions;
using Task6.Contracts.Media.V1;
using Task6.Infrastructure.Generation;
using Task6.Infrastructure.Localization;
using Task6.Infrastructure.Media;

namespace Task6.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddInfrastructure(
        this IServiceCollection services,
        IConfiguration configuration)
    {
        var mediaOptions = configuration
            .GetSection(MediaServiceOptions.SectionName)
            .Get<MediaServiceOptions>() ?? new MediaServiceOptions();

        var retryConfig = new ServiceConfig
        {
            MethodConfigs =
            {
                new MethodConfig
                {
                    Names = { MethodName.Default },
                    RetryPolicy = new RetryPolicy
                    {
                        MaxAttempts = 3,
                        InitialBackoff = TimeSpan.FromMilliseconds(200),
                        MaxBackoff = TimeSpan.FromSeconds(2),
                        BackoffMultiplier = 2,
                        RetryableStatusCodes = { StatusCode.Unavailable }
                    }
                }
            }
        };

        services.AddSingleton(mediaOptions);
        services.AddSingleton(_ => GrpcChannel.ForAddress(
            mediaOptions.Address,
            new GrpcChannelOptions
            {
                MaxReceiveMessageSize = mediaOptions.MaxReceiveMessageSizeBytes,
                ServiceConfig = retryConfig,
                DisposeHttpClient = true,
                HttpHandler = new SocketsHttpHandler
                {
                    EnableMultipleHttp2Connections = true,
                    PooledConnectionIdleTimeout = Timeout.InfiniteTimeSpan,
                    KeepAlivePingDelay = TimeSpan.FromSeconds(60),
                    KeepAlivePingTimeout = TimeSpan.FromSeconds(30)
                }
            }));
        services.AddSingleton(sp =>
            new MediaService.MediaServiceClient(sp.GetRequiredService<GrpcChannel>()));

        services.AddSingleton<IMediaCatalog, GrpcMediaCatalog>();
        services.AddSingleton<IMediaServiceClient, GrpcMediaServiceClient>();
        services.AddSingleton<JsonLocaleProvider>();
        services.AddSingleton<ILocaleProvider>(sp => sp.GetRequiredService<JsonLocaleProvider>());
        services.AddSingleton<ILocaleDatasetProvider>(sp => sp.GetRequiredService<JsonLocaleProvider>());
        services.AddSingleton<ITitleGenerator, MarkovTitleGenerator>();
        services.AddSingleton<IMovieGenerator, BogusMovieGenerator>();

        return services;
    }
}
