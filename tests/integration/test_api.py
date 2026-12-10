from __future__ import annotations

import io
import time
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from story2game.api import create_app
from story2game.config import Settings

pytestmark = pytest.mark.integration


@pytest.fixture
def client(offline_settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(offline_settings)) as c:
        yield c


def upload(client: TestClient, example_dir: Path) -> dict[str, Any]:
    files = [
        ("files", (p.name, p.read_bytes(), "text/plain"))
        for p in sorted((example_dir / "scripts").glob("*.txt"))
    ]
    res = client.post("/builds", files=files)
    assert res.status_code == 202, res.text
    body: dict[str, Any] = res.json()
    return body


def wait(client: TestClient, build_id: str, timeout: float = 30) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        body: dict[str, Any] = client.get(f"/builds/{build_id}").json()
        if body["status"] in {"done", "failed", "rejected", "awaiting_review"}:
            return body
        time.sleep(0.05)
    raise AssertionError(f"build {build_id} did not finish")


def test_health(client: TestClient) -> None:
    assert client.get("/healthz").json()["status"] == "ok"
    assert client.get("/readyz").json() == {"status": "ready", "llm": "replay"}
    assert "x-request-id" in client.get("/healthz").headers


def test_build_lifecycle(client: TestClient, example_dir: Path) -> None:
    created = upload(client, example_dir)
    assert created["status"] == "queued"
    done = wait(client, created["id"])

    assert done["status"] == "done", done
    assert done["title"] == "Pay by Friday"
    assert done["nodes"].count("recall") == 2  # the witness bug was fixed in the loop
    assert done["links"]["play"] == f"/play/index.html?game=/builds/{done['id']}/files/game.json"

    report = client.get(done["links"]["report"]).json()
    assert report["ok"] and report["simulation"]["paths"] == 2187

    game = client.get(f"/builds/{done['id']}/files/game.json")
    assert game.json()["title"] == "Pay by Friday"
    svg = client.get(f"/builds/{done['id']}/files/assets/bg/terrace.svg")
    assert svg.headers["content-type"] == "image/svg+xml"

    archive = zipfile.ZipFile(io.BytesIO(client.get(done["links"]["game"]).content))
    assert {"game.json", "manifest.json", "report.json"} <= set(archive.namelist())

    assert [b["id"] for b in client.get("/builds").json()] == [done["id"]]
    assert client.post(f"/builds/{done['id']}/approve").status_code == 409


def test_not_found_and_traversal(client: TestClient) -> None:
    assert client.get("/builds/nope").status_code == 404
    assert client.get("/builds/..%2Fmeta").status_code == 404
    assert client.get("/builds/abc/files/game.json").status_code == 404


@pytest.mark.parametrize(
    ("payload", "code"),
    [
        ([("files", ("ep1.txt", b"", "text/plain"))], 422),
        ([("files", ("ep1.txt", b"\xff\xfe\x00bad", "text/plain"))], 422),
        ([("files", ("ep1.txt", b"x" * (2 * 1024 * 1024 + 1), "text/plain"))], 413),
    ],
)
def test_upload_validation(client: TestClient, payload: list[Any], code: int) -> None:
    assert client.post("/builds", files=payload).status_code == code


def test_runtime_and_studio_are_served(client: TestClient) -> None:
    assert client.get("/", follow_redirects=False).headers["location"] == "/play/studio.html"
    assert "story2game" in client.get("/play/index.html").text
    assert client.get("/play/engine.js").status_code == 200
    assert client.get("/examples/pay-by-friday/game.json").json()["title"] == "Pay by Friday"
