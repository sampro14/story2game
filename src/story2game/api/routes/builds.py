"""/builds: submit scripts, watch a build, review it, download the game."""

from __future__ import annotations

import mimetypes
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile, status
from pydantic import BaseModel

from story2game.api.service import (
    BuildConflictError,
    BuildNotFoundError,
    BuildRecord,
    BuildService,
)
from story2game.storage import StorageError

router = APIRouter(prefix="/builds", tags=["builds"])

MAX_FILES = 20
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("audio/wav", ".wav")


def get_service(request: Request) -> BuildService:
    service: BuildService = request.app.state.builds
    return service


Service = Annotated[BuildService, Depends(get_service)]


class BuildOut(BuildRecord):
    links: dict[str, str]


class ReviewIn(BaseModel):
    approved: bool = True
    note: str = ""


def _out(record: BuildRecord) -> BuildOut:
    base = f"/builds/{record.id}"
    links = {"self": base, "report": f"{base}/report"}
    if record.status == "done":
        links |= {"game": f"{base}/game", "play": f"/play/index.html?game={base}/files/game.json"}
    if record.status == "awaiting_review":
        links["approve"] = f"{base}/approve"
    return BuildOut(**record.model_dump(), links=links)


def _record(service: BuildService, build_id: str) -> BuildRecord:
    try:
        return service.get(build_id)
    except BuildNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"build {build_id} not found") from None


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=BuildOut)
async def create_build(service: Service, files: Annotated[list[UploadFile], File()]) -> BuildOut:
    """Upload one plain-text script per episode (sorted by file name) and start a build."""
    if not 1 <= len(files) <= MAX_FILES:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"upload 1-{MAX_FILES} script files"
        )
    limit = service.settings.api.max_upload_mb * 1024 * 1024
    scripts: list[tuple[str, str]] = []
    for upload in files:
        data = await upload.read(limit + 1)
        if len(data) > limit:
            raise HTTPException(
                status.HTTP_413_CONTENT_TOO_LARGE,
                f"{upload.filename} is over {service.settings.api.max_upload_mb} MB",
            )
        try:
            text = data.decode("utf-8").strip()
        except UnicodeDecodeError:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, f"{upload.filename} is not UTF-8 text"
            ) from None
        if not text:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, f"{upload.filename} is empty"
            )
        scripts.append((upload.filename or "", text))
    return _out(service.submit([text for _, text in sorted(scripts)]))


@router.get("", response_model=list[BuildOut])
def list_builds(service: Service) -> list[BuildOut]:
    return [_out(r) for r in service.all()]


@router.get("/{build_id}", response_model=BuildOut)
def get_build(service: Service, build_id: str) -> BuildOut:
    return _out(_record(service, build_id))


@router.get("/{build_id}/report")
def get_report(service: Service, build_id: str) -> dict[str, Any]:
    """Validation, simulation and judge report (live from the graph until packaged)."""
    _record(service, build_id)
    key = f"builds/{build_id}/report.json"
    if service.storage.exists(key):
        report: dict[str, Any] = service.storage.read_json(key)
        return report
    values = service.runner.snapshot(build_id)["values"]
    if not values.get("report"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no report yet")
    return {
        **values["report"],
        "judge": values.get("judge", []),
        "attempts": values.get("attempts", {}),
    }


@router.get("/{build_id}/game")
def download_game(service: Service, build_id: str) -> Response:
    """game.json, manifest.json, report.json and assets/ as a zip."""
    record = _record(service, build_id)
    if record.status != "done":
        raise HTTPException(status.HTTP_409_CONFLICT, f"build is {record.status}")
    data = service.storage.zip(f"builds/{build_id}")
    return Response(
        data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="story2game-{build_id}.zip"'},
    )


@router.get("/{build_id}/files/{path:path}")
def get_file(service: Service, build_id: str, path: str) -> Response:
    """Serve one output file, so the runtime can play a build straight from the API."""
    _record(service, build_id)
    try:
        data = service.storage.read_bytes(f"builds/{build_id}/{path}")
    except (FileNotFoundError, StorageError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "file not found") from None
    media_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
    return Response(data, media_type=media_type, headers={"Cache-Control": "public, max-age=300"})


@router.post("/{build_id}/approve", status_code=status.HTTP_202_ACCEPTED, response_model=BuildOut)
def approve_build(service: Service, build_id: str, body: ReviewIn | None = None) -> BuildOut:
    """Human review: approve (package anyway) or reject a build waiting for review."""
    _record(service, build_id)
    review = body or ReviewIn()
    try:
        return _out(service.review(build_id, review.approved, review.note))
    except BuildConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
