from __future__ import annotations

import contextlib
import logging
import threading
import uuid
from pathlib import Path
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from media_service.domain.errors import (
    AssetNotFoundError,
    InvalidRenderRequestError,
    StorageUnavailableError,
)
from media_service.infrastructure.config import Settings

logger = logging.getLogger(__name__)


def _normalize_key(key: str) -> str:
    normalized = key.lstrip("/").replace("\\", "/")
    parts = [part for part in normalized.split("/") if part]
    if not parts or any(part == ".." for part in parts):
        raise InvalidRenderRequestError(f"Invalid asset key: '{key}'.")
    return "/".join(parts)


def _is_not_found(error: ClientError) -> bool:
    code = str(error.response.get("Error", {}).get("Code", ""))
    return code in {"NoSuchKey", "404", "NotFound"}


def _has_content(path: Path) -> bool:
    try:
        return path.stat().st_size > 0
    except OSError:
        return False


class S3AssetStore:
    """Implements AssetStorePort using S3/RustFS with local disk caching."""

    def __init__(
        self,
        settings: Settings,
        client: Any | None = None,
    ) -> None:
        self._bucket = settings.s3_bucket
        self._assets_dir = settings.assets_cache_dir
        self._assets_dir.mkdir(parents=True, exist_ok=True)
        self._assets_root = self._assets_dir.resolve()
        self._locks: dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()

        if client is not None:
            self._client = client
        else:
            addressing_style = "path" if settings.s3_force_path_style else "virtual"
            self._client = boto3.client(
                "s3",
                endpoint_url=settings.s3_service_url,
                aws_access_key_id=settings.s3_access_key,
                aws_secret_access_key=settings.s3_secret_key,
                region_name=settings.s3_region,
                config=Config(
                    connect_timeout=5,
                    read_timeout=30,
                    s3={"addressing_style": addressing_style},
                ),
            )

    def _get_lock(self, key: str) -> threading.Lock:
        with self._locks_guard:
            lock = self._locks.get(key)
            if lock is None:
                lock = threading.Lock()
                self._locks[key] = lock
            return lock

    def _resolve_target(self, normalized_key: str) -> Path:
        target = (self._assets_dir / normalized_key).resolve()
        if not target.is_relative_to(self._assets_root):
            raise InvalidRenderRequestError(f"Asset key escapes cache root: '{normalized_key}'.")
        return target

    def get_local_path(self, key: str) -> Path:
        normalized_key = _normalize_key(key)
        target = self._resolve_target(normalized_key)

        if _has_content(target):
            return target

        with self._get_lock(normalized_key):
            if _has_content(target):
                return target

            target.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = target.with_name(f"{target.name}.{uuid.uuid4().hex}.tmp")
            logger.info("Downloading s3://%s/%s -> %s", self._bucket, normalized_key, target)
            try:
                self._client.download_file(self._bucket, normalized_key, str(tmp_path))
                tmp_path.replace(target)
                return target
            except ClientError as exc:
                tmp_path.unlink(missing_ok=True)
                if _is_not_found(exc):
                    raise AssetNotFoundError(
                        f"Asset not found in S3: s3://{self._bucket}/{normalized_key}"
                    ) from exc
                raise StorageUnavailableError(
                    f"S3 error downloading s3://{self._bucket}/{normalized_key}: {exc}"
                ) from exc
            except (BotoCoreError, OSError) as exc:
                tmp_path.unlink(missing_ok=True)
                raise StorageUnavailableError(
                    f"Storage unavailable for s3://{self._bucket}/{normalized_key}: {exc}"
                ) from exc
            except Exception:
                tmp_path.unlink(missing_ok=True)
                raise

    def read_bytes(self, key: str) -> bytes:
        normalized_key = _normalize_key(key)
        try:
            response = self._client.get_object(Bucket=self._bucket, Key=normalized_key)
            with contextlib.closing(response["Body"]) as body:
                return body.read()
        except ClientError as exc:
            if _is_not_found(exc):
                raise AssetNotFoundError(
                    f"Asset not found in S3: s3://{self._bucket}/{normalized_key}"
                ) from exc
            raise StorageUnavailableError(
                f"S3 error reading s3://{self._bucket}/{normalized_key}: {exc}"
            ) from exc
        except (BotoCoreError, OSError) as exc:
            raise StorageUnavailableError(
                f"Storage unavailable for s3://{self._bucket}/{normalized_key}: {exc}"
            ) from exc
