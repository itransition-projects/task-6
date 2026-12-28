using Grpc.Core;
using Task6.Application.Exceptions;

namespace Task6.Infrastructure.Media;

internal static class GrpcExceptionTranslator
{
    public static MediaServiceException Translate(RpcException exception)
    {
        var kind = exception.StatusCode switch
        {
            StatusCode.NotFound => MediaServiceErrorKind.NotFound,
            StatusCode.InvalidArgument => MediaServiceErrorKind.InvalidRequest,
            StatusCode.Unavailable or StatusCode.DeadlineExceeded => MediaServiceErrorKind.Unavailable,
            _ => MediaServiceErrorKind.UpstreamError
        };

        var detail = string.IsNullOrWhiteSpace(exception.Status.Detail)
            ? $"Media service call failed with status {exception.StatusCode}."
            : exception.Status.Detail;

        return new MediaServiceException(kind, detail, exception);
    }
}
