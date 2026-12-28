from __future__ import annotations

import logging
from concurrent import futures

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc

from media_service.application.use_cases import (
    GetCatalogUseCase,
    GetHealthUseCase,
    RenderPosterUseCase,
    RenderTrailerUseCase,
)
from media_service.infrastructure.catalog.sqlite_catalog_repo import SqliteCatalogRepository
from media_service.infrastructure.config import Settings, settings
from media_service.infrastructure.rendering.ffmpeg_trailer import FfmpegTrailerRenderer
from media_service.infrastructure.rendering.poster_renderer import PosterRenderer
from media_service.infrastructure.rendering.typography import FontRegistry
from media_service.infrastructure.storage.disk_render_cache import DiskRenderCache
from media_service.infrastructure.storage.s3_asset_store import S3AssetStore
from media_service.presentation.generated import media_service_pb2_grpc as pb_grpc
from media_service.presentation.servicer import MediaServiceServicer

logger = logging.getLogger(__name__)


def build_server(app_settings: Settings) -> grpc.Server:
    """Composition root: wire infrastructure adapters into use cases and gRPC server."""
    asset_store = S3AssetStore(app_settings)
    catalog_repo = SqliteCatalogRepository(app_settings.catalog_db_path)
    render_cache = DiskRenderCache(app_settings.renders_cache_dir)
    fonts = FontRegistry()

    poster_renderer = PosterRenderer(
        asset_store=asset_store,
        ffmpeg_bin=app_settings.ffmpeg_bin,
        fonts=fonts,
    )
    trailer_renderer = FfmpegTrailerRenderer(
        asset_store=asset_store,
        ffmpeg_bin=app_settings.ffmpeg_bin,
        fonts=fonts,
    )

    servicer = MediaServiceServicer(
        get_health=GetHealthUseCase(catalog_repo),
        get_catalog=GetCatalogUseCase(catalog_repo),
        render_poster=RenderPosterUseCase(cache=render_cache, renderer=poster_renderer),
        render_trailer=RenderTrailerUseCase(cache=render_cache, renderer=trailer_renderer),
    )

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=app_settings.max_workers))
    pb_grpc.add_MediaServiceServicer_to_server(servicer, server)

    health_servicer = health.HealthServicer()
    health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)
    health_servicer.set(
        "task6.media.v1.MediaService",
        health_pb2.HealthCheckResponse.SERVING,
    )
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)
    return server


def serve() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    server = build_server(settings)
    bind_address = f"{settings.grpc_host}:{settings.grpc_port}"
    server.add_insecure_port(bind_address)
    logger.info(
        "Starting Task6 gRPC MediaService on %s (catalog=%s, s3=%s/%s)",
        bind_address,
        settings.catalog_db_path,
        settings.s3_service_url,
        settings.s3_bucket,
    )
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
