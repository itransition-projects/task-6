namespace Task6.Application.Exceptions;

public sealed class ResourceNotFoundException(string message) : Exception(message);
