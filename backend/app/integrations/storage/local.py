from pathlib import Path

from fastapi import status

from app.core.exceptions import AppError
from app.integrations.storage.base import StorageBackend


class LocalStorageBackend(StorageBackend):
    def __init__(self, base_dir: str) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, storage_key: str) -> Path:
        if ".." in storage_key or storage_key.startswith(("/", "\\")):
            raise AppError(
                code="UNSAFE_STORAGE_KEY",
                message="Invalid document storage path.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        target = (self.base_dir / storage_key).resolve()
        if not target.is_relative_to(self.base_dir):
            raise AppError(
                code="PATH_TRAVERSAL_BLOCKED",
                message="Unsafe file path rejected.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return target

    def save_bytes(self, *, storage_key: str, data: bytes) -> None:
        path = self._safe_path(storage_key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def read_bytes(self, *, storage_key: str) -> bytes:
        path = self._safe_path(storage_key)
        if not path.is_file():
            raise AppError(
                code="FILE_NOT_FOUND",
                message="Stored document file could not be located.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return path.read_bytes()

    def delete(self, *, storage_key: str) -> None:
        path = self._safe_path(storage_key)
        if path.is_file():
            path.unlink()
