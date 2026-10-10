import json
from services.storage_service import StorageService
from models.social_track_state import SocialTrackState


class SocialFullStateService:
    """
    Mirrors BlogFullStateService, but always keyed by the real project id
    (state.parent_project_id) — not state.project_id, which is the fake,
    namespaced id the reused Video agents use internally for their own
    storage paths. The API layer only ever knows the real project id, so
    this is the id it must be filed under to be found again.
    """

    @staticmethod
    def _path(parent_project_id: str):
        project_dir = StorageService.get_project_path(parent_project_id)
        return project_dir / "social_state.json"

    @staticmethod
    def save(state: SocialTrackState):
        path = SocialFullStateService._path(state.parent_project_id)
        data = {
            "project_id":           state.project_id,
            "parent_project_id":    state.parent_project_id,
            "topic":                state.topic,
            "video_type":           state.video_type,
            "duration":             state.duration,
            "voice":                state.voice,
            "style":                state.style,
            "language":             state.language,
            "mode":                 state.mode,
            "defer_publishing":    state.defer_publishing,
            "user_id":              state.user_id,
            "publish_platforms":    state.publish_platforms,
            "custom_script":        state.custom_script,
            "ai_model":             state.ai_model,
            "image_source":         state.image_source,
            "subtitles":            state.subtitles,
            "aspect_ratio":         state.aspect_ratio,
            "caption_style":        state.caption_style,
            "status":               state.status,
            "current_step":         state.current_step,
            "progress":             state.progress,
            "research":             state.research,
            "sources":              state.sources,
            "content_intent_graph": state.content_intent_graph,
            "brand_profile":        state.brand_profile,
            "script":               state.script,
            "scene_plan":           state.scene_plan,
            "image_paths":          state.image_paths,
            "audio_path":           state.audio_path,
            "subtitle_path":        state.subtitle_path,
            "video_path":           state.video_path,
            "thumbnail_paths":      state.thumbnail_paths,
            "seo_data":             state.seo_data,
            "publish_data":         state.publish_data,
            "last_error":           state.last_error,
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    @staticmethod
    def load(parent_project_id: str):
        path = SocialFullStateService._path(parent_project_id)
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def load_as_state(parent_project_id: str):
        data = SocialFullStateService.load(parent_project_id)
        if not data:
            return None
        valid_fields = set(SocialTrackState.__dataclass_fields__.keys())
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return SocialTrackState(**filtered)
