from media_service.application.ports import CatalogRepositoryPort
from media_service.domain.models import MediaCatalogSnapshot


class GetCatalogUseCase:
    def __init__(self, catalog_repo: CatalogRepositoryPort) -> None:
        self._catalog_repo = catalog_repo

    def execute(self) -> MediaCatalogSnapshot:
        return self._catalog_repo.get_snapshot()
