import json
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from services.storage_service import StorageService


class StageAuditService:
    """Persist stage timing and outcome records without affecting a pipeline."""

    @staticmethod
    def start(project_id: str, track: str, stage: str) -> dict:
        started = datetime.now(timezone.utc)
        return {
            "run_id": uuid4().hex,
            "project_id": project_id,
            "track": track,
            "stage": stage,
            "started_at_utc": started.isoformat(),
            "_started_monotonic": time.monotonic(),
        }

    @staticmethod
    def finish(token: dict, outcome: str, error: str = "") -> None:
        if not token:
            return
        try:
            ended = datetime.now(timezone.utc)
            elapsed = max(0.0, time.monotonic() - token.pop("_started_monotonic", time.monotonic()))
            record = {
                **token,
                "finished_at_utc": ended.isoformat(),
                "duration_seconds": round(elapsed, 3),
                "outcome": outcome,
            }
            if error:
                record["error"] = str(error)[:1200]
            folder = StorageService.get_project_path(token["project_id"]) / "stage_audit"
            folder.mkdir(parents=True, exist_ok=True)
            target = folder / f"{token['track']}_{token['stage']}_{token['run_id']}.json"
            temp = target.with_suffix(".tmp")
            temp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            temp.replace(target)
        except Exception as exc:
            print(f"[StageAudit] Could not save timing record: {exc}")
