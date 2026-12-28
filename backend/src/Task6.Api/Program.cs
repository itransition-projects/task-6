using System.Text.Json.Serialization;
using Scalar.AspNetCore;
using Task6.Api.Middleware;
using Task6.Application;
using Task6.Application.Abstractions;
using Task6.Infrastructure;

var builder = WebApplication.CreateBuilder(args);

builder.Services
    .AddControllers()
    .AddJsonOptions(options =>
    {
        options.JsonSerializerOptions.Converters.Add(new JsonStringEnumConverter());
    });

builder.Services.AddProblemDetails();
builder.Services.AddExceptionHandler<GlobalExceptionHandler>();
builder.Services.AddOpenApi();
builder.Services.AddApplication();
builder.Services.AddInfrastructure(builder.Configuration);

builder.Services.AddCors(options =>
{
    options.AddPolicy("Frontend", policy =>
        policy.AllowAnyOrigin()
              .AllowAnyHeader()
              .AllowAnyMethod());
});

var app = builder.Build();

app.UseExceptionHandler();

if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();
    app.MapScalarApiReference();
}

var urls = app.Configuration["ASPNETCORE_URLS"] ?? string.Empty;
var hasHttps = urls.Contains("https://", StringComparison.OrdinalIgnoreCase) ||
               !string.IsNullOrEmpty(app.Configuration["ASPNETCORE_HTTPS_PORT"]);
if (hasHttps)
{
    app.UseHttpsRedirection();
}

app.UseCors("Frontend");
app.MapControllers();

app.MapGet("/health", async (IMediaServiceClient mediaClient, CancellationToken cancellationToken) =>
{
    var healthy = await mediaClient.IsHealthyAsync(cancellationToken);
    return healthy
        ? Results.Ok(new { status = "ok", mediaService = "healthy" })
        : Results.Json(
            new { status = "degraded", mediaService = "unhealthy" },
            statusCode: StatusCodes.Status503ServiceUnavailable);
});

app.Run();
