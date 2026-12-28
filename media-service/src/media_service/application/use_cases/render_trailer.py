import threading

from media_service.application.ports import TrailerCachePort, TrailerRendererPort
from media_service.domain.errors import InvalidRenderRequestError
from media_service.domain.models import RenderedFile, RenderTrailerCommand

TRAILER_CONTENT_TYPE = "video/mp4"


class RenderTrailerUseCase:
    def __init__(
        self,
        cache: TrailerCachePort,
        renderer: TrailerRendererPort,
    ) -> None:
        self._cache = cache
        self._renderer = renderer
        self._locks: dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()

    def _get_lock(self, key: str) -> threading.Lock:
        with self._locks_guard:
            lock = self._locks.get(key)
            if lock is None:
                lock = threading.Lock()
                self._locks[key] = lock
            return lock

    def execute(self, command: RenderTrailerCommand) -> RenderedFile:
        cache_key = command.movie.cache_key.strip()
        if not cache_key:
            raise InvalidRenderRequestError("movie.cache_key must not be empty.")
        if not command.clips:
            raise InvalidRenderRequestError("clips must contain at least one clip.")
        if command.duration_seconds <= 0:
            raise InvalidRenderRequestError("duration_seconds must be positive.")
        if any(not clip.clip_key.strip() for clip in command.clips):
            raise InvalidRenderRequestError("every clip must specify a non-empty clip_key.")

        cached_path = self._cache.get_trailer_path(cache_key)
        if cached_path is not None:
            return RenderedFile(path=cached_path, content_type=TRAILER_CONTENT_TYPE)

        with self._get_lock(cache_key):
            cached_path = self._cache.get_trailer_path(cache_key)
            if cached_path is not None:
                return RenderedFile(path=cached_path, content_type=TRAILER_CONTENT_TYPE)

            output_path = self._cache.reserve_trailer_path(cache_key)
            return self._renderer.render_trailer(command, output_path)
