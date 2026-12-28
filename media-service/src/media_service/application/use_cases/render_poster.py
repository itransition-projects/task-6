import threading

from media_service.application.ports import PosterCachePort, PosterRendererPort
from media_service.domain.errors import InvalidRenderRequestError
from media_service.domain.models import RenderedMedia, RenderPosterCommand

POSTER_CONTENT_TYPE = "image/jpeg"


class RenderPosterUseCase:
    def __init__(
        self,
        cache: PosterCachePort,
        renderer: PosterRendererPort,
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

    def execute(self, command: RenderPosterCommand) -> RenderedMedia:
        cache_key = command.movie.cache_key.strip()
        if not cache_key:
            raise InvalidRenderRequestError("movie.cache_key must not be empty.")
        if not command.primary_clip.clip_key.strip():
            raise InvalidRenderRequestError("primary_clip.clip_key must not be empty.")

        cached = self._cache.get_poster(cache_key)
        if cached is not None:
            return RenderedMedia(data=cached, content_type=POSTER_CONTENT_TYPE)

        with self._get_lock(cache_key):
            cached = self._cache.get_poster(cache_key)
            if cached is not None:
                return RenderedMedia(data=cached, content_type=POSTER_CONTENT_TYPE)

            rendered = self._renderer.render_poster(command)
            self._cache.save_poster(cache_key, rendered.data)
            return rendered
