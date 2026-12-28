class MediaServiceError(Exception):
    """Base error for domain and application failures."""


class AssetNotFoundError(MediaServiceError):
    """Raised when a required media object is missing in storage."""


class StorageUnavailableError(MediaServiceError):
    """Raised when backing object storage cannot be reached or fails."""


class CatalogLoadError(MediaServiceError):
    """Raised when the media catalog cannot be loaded or parsed."""


class InvalidRenderRequestError(MediaServiceError):
    """Raised when a poster or trailer render command fails domain validation."""


class RenderError(MediaServiceError):
    """Raised when media rendering fails."""
