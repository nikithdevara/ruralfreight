from abc import ABC, abstractmethod


class StorageBackend(ABC):
    @abstractmethod
    def save_bytes(self, *, storage_key: str, data: bytes) -> None:
        """Persist raw file bytes under the given safe storage key."""

    @abstractmethod
    def read_bytes(self, *, storage_key: str) -> bytes:
        """Retrieve file bytes for the given storage key."""

    @abstractmethod
    def delete(self, *, storage_key: str) -> None:
        """Remove file if present."""
