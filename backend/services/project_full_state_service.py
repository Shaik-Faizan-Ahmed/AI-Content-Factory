import json
from pathlib import Path
from services.storage_service import StorageService
from services.project_registry_service import ProjectRegistryService
from models.project_state import ProjectState

BACKEND_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BACKEND_DIR / "storage"
BASE_URL = "http://localhost:8000"


def _to_url(path: str) -> str:
    if not path:
        return ""
    p = Path(path).resolve()
    try:
        rel = p.relative_to(STORAGE_DIR)
        return f"{BASE_URL}/storage/{rel.as_posix()}"
    except Exception:
        return path


class ProjectFullStateService:

    @staticmethod
    def save(state):
        project_dir = StorageService.get_project_path(state.project_id)
        path = project_dir / "state.json"
        registry_entry = ProjectRegistryService.get_project(state.project_id) or {}
        data = {
            "project_id":      state.project_id,
            "topic":           state.topic,
            "video_type":      state.video_type,
            "duration":        state.duration,
            "voice":           state.voice,
            "style":           state.style,
            "language":        state.language,
            "mode":            state.mode,
            "custom_script":   state.custom_script,
            "ai_model":        state.ai_model,
            "subtitles":       state.subtitles,
            "status":          registry_entry.get("status", state.status),
            "current_step":    registry_entry.get("current_step", state.current_step),
            "progress":        registry_entry.get("progress", state.progress),
            "research":        state.research,
            "sources":         getattr(state, "sources", []),
            "script":          state.script,
            "scene_plan":      state.scene_plan,
            "image_paths":     state.image_paths,
            "audio_path":      state.audio_path,
            "subtitle_path":   state.subtitle_path,
            "video_path":      state.video_path,
            "thumbnail_paths": state.thumbnail_paths,
            "seo_data":        state.seo_data,
            "publish_data":    state.publish_data,
            "last_error":      getattr(state, "last_error", None),
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        if state.thumbnail_paths:
            first_thumb_url = _to_url(state.thumbnail_paths[0])
            ProjectRegistryService.update_project(
                state.project_id,
                {"thumbnail_url": first_thumb_url}
            )

    @staticmethod
    def save_raw(project_id: str, data: dict):
        """Write an already-assembled dict directly to state.json."""
        project_dir = StorageService.get_project_path(project_id)
        path = project_dir / "state.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    @staticmethod
    def load(project_id: str):
        project_dir = StorageService.get_project_path(project_id)
        path = project_dir / "state.json"
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        registry_entry = ProjectRegistryService.get_project(project_id) or {}
        data["status"] = registry_entry.get("status", data.get("status", "queued"))
        data["current_step"] = registry_entry.get("current_step", data.get("current_step", "queued"))
        data["progress"] = registry_entry.get("progress", data.get("progress", 0))
        return data

    @staticmethod
    def load_as_state(project_id: str):
        """
        Load the persisted state.json and rebuild it into a real ProjectState
        object (rather than a raw dict). Used by ContentWorkflow to resume
        the pipeline after a stage has been regenerated following a failure.
        Unknown/extra keys in the JSON are dropped so this stays safe even if
        state.json contains derived fields (e.g. *_url) that aren't part of
        the ProjectState dataclass.
        """
        data = ProjectFullStateService.load(project_id)
        if not data:
            return None
        valid_fields = set(ProjectState.__dataclass_fields__.keys())
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return ProjectState(**filtered)
