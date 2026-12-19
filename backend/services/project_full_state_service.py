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
            "project_id":           state.project_id,
            "topic":                state.topic,
            "video_type":           state.video_type,
            "duration":             state.duration,
            "voice":                state.voice,
            "style":                state.style,
            "language":             state.language,
            "mode":                 state.mode,
            "custom_script":        state.custom_script,
            "ai_model":             state.ai_model,
            "image_source":         getattr(state, "image_source", "ai"),
            "subtitles":            state.subtitles,
            "aspect_ratio":         getattr(state, "aspect_ratio", "16:9"),
            "brand_profile":        getattr(state, "brand_profile", {}),
            "include_brand_opening": getattr(state, "include_brand_opening", True),
            "include_brand_closing": getattr(state, "include_brand_closing", True),
            "defer_publishing":     getattr(state, "defer_publishing", False),
            "status":               registry_entry.get("status", state.status),
            "current_step":         registry_entry.get("current_step", state.current_step),
            "progress":             registry_entry.get("progress", state.progress),
            "research":             state.research,
            "sources":              getattr(state, "sources", []),
            "evidence_chunks":      getattr(state, "evidence_chunks", []),
            "research_warnings":    getattr(state, "research_warnings", []),
            "content_intent_graph": getattr(state, "content_intent_graph", {}),
            "script":               state.script,
            "scene_plan":           state.scene_plan,
            "image_paths":          state.image_paths,
            "audio_path":           state.audio_path,
            "subtitle_path":        state.subtitle_path,
            "video_path":           state.video_path,
            "thumbnail_paths":      state.thumbnail_paths,
            "seo_data":             state.seo_data,
            "publish_data":         state.publish_data,
            "last_error":           getattr(state, "last_error", None),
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
        data["status"]       = registry_entry.get("status",       data.get("status",       "queued"))
        data["current_step"] = registry_entry.get("current_step", data.get("current_step", "queued"))
        data["progress"]     = registry_entry.get("progress",     data.get("progress",     0))
        return data

    @staticmethod
    def load_as_state(project_id: str):
        data = ProjectFullStateService.load(project_id)
        if not data:
            return None
        valid_fields = set(ProjectState.__dataclass_fields__.keys())
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return ProjectState(**filtered)
