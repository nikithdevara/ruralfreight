from app.core.config import get_settings
from app.integrations.storage.base import StorageBackend
from app.integrations.storage.local import LocalStorageBackend


def get_storage_backend() -> StorageBackend:
    settings = get_settings()
    return LocalStorageBackend(settings.local_storage_path)
