from media_service.application.ports import CatalogRepositoryPort
from media_service.domain.errors import CatalogLoadError
from media_service.domain.models import HealthStatus


class GetHealthUseCase:
    def __init__(self, catalog_repo: CatalogRepositoryPort) -> None:
        self._catalog_repo = catalog_repo

    def execute(self) -> HealthStatus:
        try:
            snapshot = self._catalog_repo.get_snapshot()
        except CatalogLoadError as exc:
            return HealthStatus(status=f"degraded: {exc}")

        return HealthStatus(
            status="ok",
            clip_count=len(snapshot.clips),
            audio_track_count=len(snapshot.audio_tracks),
        )
