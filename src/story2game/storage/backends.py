"""Storage backends for build outputs (local folder in v1; S3 slots in later)."""

from __future__ import annotations

import io
import json
import zipfile
from abc import ABC, abstractmethod
from pathlib import Path, PurePosixPath
from typing import Any

from story2game.config import StorageSettings
from story2game.registry import Registry


class StorageError(RuntimeError):
    pass


def _clean_key(key: str) -> str:
    """Normalise a key and refuse anything that could escape the storage root."""
    path = PurePosixPath(key)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise StorageError(f"invalid storage key: {key!r}")
    return str(path)


class Storage(ABC):
    def __init__(self, settings: StorageSettings | None = None) -> None:
        self.settings = settings or StorageSettings()

    @abstractmethod
    def write_bytes(self, key: str, data: bytes) -> None: ...

    @abstractmethod
    def read_bytes(self, key: str) -> bytes: ...

    @abstractmethod
    def exists(self, key: str) -> bool: ...

    @abstractmethod
    def list(self, prefix: str) -> list[str]: ...

    def write_json(self, key: str, value: Any) -> None:
        self.write_bytes(key, json.dumps(value, ensure_ascii=False, indent=1).encode("utf-8"))

    def read_json(self, key: str) -> Any:
        return json.loads(self.read_bytes(key))

    def zip(self, prefix: str) -> bytes:
        """Zip every object under ``prefix`` (paths inside the zip are relative to it)."""
        prefix = _clean_key(prefix).rstrip("/") + "/"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for key in self.list(prefix):
                zf.writestr(key[len(prefix) :], self.read_bytes(key))
        return buf.getvalue()


STORAGE_BACKENDS: Registry[Storage] = Registry("storage backend")


@STORAGE_BACKENDS.register("local")
class LocalStorage(Storage):
    def __init__(self, settings: StorageSettings | None = None) -> None:
        super().__init__(settings)
        self.root = self.settings.root.resolve()

    def _path(self, key: str) -> Path:
        return self.root / _clean_key(key)

    def write_bytes(self, key: str, data: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)  # atomic on POSIX

    def read_bytes(self, key: str) -> bytes:
        path = self._path(key)
        if not path.is_file():
            raise FileNotFoundError(key)
        return path.read_bytes()

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def list(self, prefix: str) -> list[str]:
        base = self._path(prefix.rstrip("/"))
        if not base.is_dir():
            return []
        return sorted(
            str(p.relative_to(self.root).as_posix())
            for p in base.rglob("*")
            if p.is_file() and not p.name.endswith(".tmp")
        )


@STORAGE_BACKENDS.register("memory")
class MemoryStorage(Storage):
    def __init__(self, settings: StorageSettings | None = None) -> None:
        super().__init__(settings)
        self.objects: dict[str, bytes] = {}

    def write_bytes(self, key: str, data: bytes) -> None:
        self.objects[_clean_key(key)] = data

    def read_bytes(self, key: str) -> bytes:
        try:
            return self.objects[_clean_key(key)]
        except KeyError:
            raise FileNotFoundError(key) from None

    def exists(self, key: str) -> bool:
        return _clean_key(key) in self.objects

    def list(self, prefix: str) -> list[str]:
        prefix = _clean_key(prefix).rstrip("/") + "/"
        return sorted(k for k in self.objects if k.startswith(prefix))


class StorageFactory:
    @staticmethod
    def create(settings: StorageSettings) -> Storage:
        return STORAGE_BACKENDS.get(settings.backend)(settings)
