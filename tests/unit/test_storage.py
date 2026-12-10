from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest

from story2game.config import StorageSettings
from story2game.storage import LocalStorage, MemoryStorage, Storage, StorageError


@pytest.fixture(params=["local", "memory"])
def storage(request: pytest.FixtureRequest, tmp_path: Path) -> Storage:
    if request.param == "local":
        return LocalStorage(StorageSettings(root=tmp_path))
    return MemoryStorage()


def test_round_trip_list_and_zip(storage: Storage) -> None:
    storage.write_json("builds/b1/game.json", {"a": 1})
    storage.write_bytes("builds/b1/assets/bg/x.svg", b"<svg/>")
    storage.write_bytes("builds/b2/game.json", b"{}")
    assert storage.read_json("builds/b1/game.json") == {"a": 1}
    assert storage.list("builds/b1") == ["builds/b1/assets/bg/x.svg", "builds/b1/game.json"]
    names = zipfile.ZipFile(io.BytesIO(storage.zip("builds/b1"))).namelist()
    assert sorted(names) == ["assets/bg/x.svg", "game.json"]
    assert storage.exists("builds/b2/game.json")
    assert not storage.exists("builds/b3/game.json")


@pytest.mark.parametrize("key", ["../etc/passwd", "/abs", "builds/../../x", ""])
def test_path_traversal_is_refused(storage: Storage, key: str) -> None:
    with pytest.raises(StorageError):
        storage.write_bytes(key, b"x")


def test_missing_key(storage: Storage) -> None:
    with pytest.raises(FileNotFoundError):
        storage.read_bytes("builds/none.json")
