from __future__ import annotations

import logging

import grpc

from media_service.application.use_cases import (
    GetCatalogUseCase,
    GetHealthUseCase,
    RenderPosterUseCase,
    RenderTrailerUseCase,
)
from media_service.domain.errors import (
    AssetNotFoundError,
    CatalogLoadError,
    InvalidRenderRequestError,
    RenderError,
    StorageUnavailableError,
)
from media_service.presentation.generated import media_service_pb2 as pb
from media_service.presentation.generated import media_service_pb2_grpc as pb_grpc
from media_service.presentation.mappers import (
    map_catalog_response,
    map_health_response,
    map_poster_command,
    map_trailer_command,
)

logger = logging.getLogger(__name__)

STREAM_CHUNK_SIZE = 64 * 1024


def _abort_for_error(context: grpc.ServicerContext, exc: Exception) -> None:
    if isinstance(exc, InvalidRenderRequestError):
        context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))
    elif isinstance(exc, AssetNotFoundError):
        context.abort(grpc.StatusCode.NOT_FOUND, str(exc))
    elif isinstance(exc, (CatalogLoadError, StorageUnavailableError)):
        context.abort(grpc.StatusCode.UNAVAILABLE, str(exc))
    elif isinstance(exc, RenderError):
        logger.error("Render error: %s", exc)
        context.abort(grpc.StatusCode.INTERNAL, str(exc))
    else:
        logger.exception("Unhandled error in MediaService")
        context.abort(grpc.StatusCode.INTERNAL, "Internal media service error.")


class MediaServiceServicer(pb_grpc.MediaServiceServicer):
    """Thin gRPC adapter delegating all work to application use cases."""

    def __init__(
        self,
        *,
        get_health: GetHealthUseCase,
        get_catalog: GetCatalogUseCase,
        render_poster: RenderPosterUseCase,
        render_trailer: RenderTrailerUseCase,
    ) -> None:
        self._get_health = get_health
        self._get_catalog = get_catalog
        self._render_poster = render_poster
        self._render_trailer = render_trailer

    def Health(self, request: pb.HealthRequest, context: grpc.ServicerContext) -> pb.HealthResponse:
        status = self._get_health.execute()
        return map_health_response(status)

    def GetCatalog(
        self,
        request: pb.GetCatalogRequest,
        context: grpc.ServicerContext,
    ) -> pb.GetCatalogResponse:
        try:
            snapshot = self._get_catalog.execute()
            return map_catalog_response(snapshot)
        except Exception as exc:
            _abort_for_error(context, exc)
            raise

    def RenderPoster(
        self,
        request: pb.RenderPosterRequest,
        context: grpc.ServicerContext,
    ) -> pb.RenderPosterResponse:
        try:
            rendered = self._render_poster.execute(map_poster_command(request))
            return pb.RenderPosterResponse(
                data=rendered.data,
                content_type=rendered.content_type,
            )
        except Exception as exc:
            _abort_for_error(context, exc)
            raise

    def RenderTrailer(
        self,
        request: pb.RenderTrailerRequest,
        context: grpc.ServicerContext,
    ):
        try:
            rendered = self._render_trailer.execute(map_trailer_command(request))
            with rendered.path.open("rb") as stream:
                first_chunk = True
                while chunk := stream.read(STREAM_CHUNK_SIZE):
                    yield pb.MediaChunk(
                        data=chunk,
                        content_type=rendered.content_type if first_chunk else "",
                    )
                    first_chunk = False
        except Exception as exc:
            _abort_for_error(context, exc)
            raise
