"""Background build service behind the API.

Builds run on a thread pool. Each build's status record lives in storage
(``meta/<id>.json``) so the API stays stateless; graph state lives in the
checkpointer, so an interrupted build can be resumed by id.
"""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from story2game.config import Settings
from story2game.log import get_logger
from story2game.pipeline import BuildRunner, RunResult
from story2game.storage import Storage

log = get_logger(__name__)

TERMINAL = {"done", "failed", "rejected"}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class BuildRecord(BaseModel):
    id: str
    status: str = "queued"
    node: str | None = None
    nodes: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=_now)
    updated_at: str = Field(default_factory=_now)
    scripts: int = 0
    title: str | None = None
    error: str | None = None
    errors: list[dict[str, Any]] = Field(default_factory=list)
    attempts: dict[str, int] = Field(default_factory=dict)


class BuildNotFoundError(LookupError):
    pass


class BuildConflictError(RuntimeError):
    pass


class BuildService:
    def __init__(self, settings: Settings, runner: BuildRunner | None = None) -> None:
        self.settings = settings
        self.runner = runner or BuildRunner(settings)
        self.storage: Storage = self.runner.storage
        self.pool = ThreadPoolExecutor(max_workers=settings.api.workers, thread_name_prefix="build")
        self.futures: dict[str, Future[None]] = {}
        self._lock = threading.Lock()

    # -- records ---------------------------------------------------------------------

    def _key(self, build_id: str) -> str:
        return f"meta/{build_id}.json"

    def _save(self, record: BuildRecord) -> BuildRecord:
        record.updated_at = _now()
        with self._lock:
            self.storage.write_json(self._key(record.id), record.model_dump())
        return record

    def get(self, build_id: str) -> BuildRecord:
        if not build_id.isalnum() or not self.storage.exists(self._key(build_id)):
            raise BuildNotFoundError(build_id)
        return BuildRecord.model_validate(self.storage.read_json(self._key(build_id)))

    def all(self) -> list[BuildRecord]:
        records = [
            BuildRecord.model_validate(self.storage.read_json(k))
            for k in self.storage.list("meta")
            if k.endswith(".json")
        ]
        return sorted(records, key=lambda r: r.created_at, reverse=True)

    # -- lifecycle -------------------------------------------------------------------

    def submit(self, scripts: list[str]) -> BuildRecord:
        record = self._save(BuildRecord(id=uuid.uuid4().hex[:12], scripts=len(scripts)))
        self.futures[record.id] = self.pool.submit(
            self._run, record.id, lambda h: self.runner.start(record.id, scripts, h)
        )
        log.info("build_submitted", build_id=record.id, scripts=len(scripts))
        return record

    def review(self, build_id: str, approved: bool, note: str = "") -> BuildRecord:
        record = self.get(build_id)
        if record.status != "awaiting_review":
            raise BuildConflictError(f"build {build_id} is {record.status}, not awaiting_review")
        record.status = "resuming"
        self._save(record)
        self.futures[build_id] = self.pool.submit(
            self._run, build_id, lambda h: self.runner.resume(build_id, approved, note, h)
        )
        return record

    def _run(self, build_id: str, job: Any) -> None:
        def on_event(node: str, update: dict[str, Any]) -> None:
            record = self.get(build_id)
            record.node = node
            record.nodes.append(node)
            record.status = update.get("status", record.status)
            if "errors" in update:
                record.errors = update["errors"]
            if "attempts" in update:
                record.attempts = update["attempts"]
            if update.get("bible"):
                record.title = update["bible"].get("title")
            self._save(record)

        try:
            result: RunResult = job(on_event)
        except Exception as exc:
            log.exception("build_failed", build_id=build_id)
            record = self.get(build_id)
            record.status, record.error = "failed", f"{type(exc).__name__}: {exc}"
            self._save(record)
            return
        record = self.get(build_id)
        record.status = result.status
        self._save(record)
        log.info("build_finished", build_id=build_id, status=result.status)

    def shutdown(self) -> None:
        self.pool.shutdown(wait=False, cancel_futures=True)
