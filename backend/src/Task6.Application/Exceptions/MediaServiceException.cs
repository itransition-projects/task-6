namespace Task6.Application.Exceptions;

public enum MediaServiceErrorKind
{
    NotFound,
    InvalidRequest,
    Unavailable,
    UpstreamError
}

public sealed class MediaServiceException(
    MediaServiceErrorKind kind,
    string message,
    Exception? innerException = null) : Exception(message, innerException)
{
    public MediaServiceErrorKind Kind { get; } = kind;
}
