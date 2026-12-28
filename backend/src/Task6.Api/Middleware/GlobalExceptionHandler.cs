using FluentValidation;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Mvc;
using Task6.Application.Exceptions;

namespace Task6.Api.Middleware;

public sealed class GlobalExceptionHandler(
    ILogger<GlobalExceptionHandler> logger,
    IHostEnvironment environment) : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(
        HttpContext httpContext,
        Exception exception,
        CancellationToken cancellationToken)
    {
        if (exception is ValidationException validationException)
        {
            var errors = validationException.Errors
                .GroupBy(e => e.PropertyName)
                .ToDictionary(
                    g => g.Key,
                    g => g.Select(e => e.ErrorMessage).Distinct().ToArray());

            var problem = new ValidationProblemDetails(errors)
            {
                Status = StatusCodes.Status400BadRequest,
                Title = "One or more validation errors occurred."
            };

            httpContext.Response.StatusCode = StatusCodes.Status400BadRequest;
            await httpContext.Response.WriteAsJsonAsync(problem, cancellationToken);
            return true;
        }

        if (exception is ResourceNotFoundException notFoundException)
        {
            var problem = new ProblemDetails
            {
                Status = StatusCodes.Status404NotFound,
                Title = "Resource not found.",
                Detail = notFoundException.Message
            };

            httpContext.Response.StatusCode = StatusCodes.Status404NotFound;
            await httpContext.Response.WriteAsJsonAsync(problem, cancellationToken);
            return true;
        }

        if (exception is MediaServiceException mediaException)
        {
            var statusCode = mediaException.Kind switch
            {
                MediaServiceErrorKind.NotFound => StatusCodes.Status404NotFound,
                MediaServiceErrorKind.InvalidRequest => StatusCodes.Status400BadRequest,
                MediaServiceErrorKind.Unavailable => StatusCodes.Status503ServiceUnavailable,
                _ => StatusCodes.Status502BadGateway
            };

            if (mediaException.Kind is MediaServiceErrorKind.InvalidRequest or MediaServiceErrorKind.NotFound)
            {
                logger.LogWarning(
                    "Media service request rejected with error kind {ErrorKind}: {Detail}",
                    mediaException.Kind,
                    mediaException.Message);
            }
            else
            {
                logger.LogWarning(
                    mediaException,
                    "Media service request failed with error kind {ErrorKind}",
                    mediaException.Kind);
            }

            var exposeDetail = environment.IsDevelopment() ||
                mediaException.Kind is MediaServiceErrorKind.InvalidRequest or MediaServiceErrorKind.NotFound;

            var problem = new ProblemDetails
            {
                Status = statusCode,
                Title = "Media service error.",
                Detail = exposeDetail ? mediaException.Message : "The media service failed to process the request."
            };

            httpContext.Response.StatusCode = statusCode;
            await httpContext.Response.WriteAsJsonAsync(problem, cancellationToken);
            return true;
        }

        return false;
    }
}
