import json
from services.storage_service import StorageService
from models.blog_track_state import BlogTrackState


class BlogFullStateService:

    @staticmethod
    def _path(project_id: str):
        project_dir = StorageService.get_project_path(project_id)
        return project_dir / "blog_state.json"

    @staticmethod
    def save(state: BlogTrackState):
        path = BlogFullStateService._path(state.project_id)
        data = {
            "project_id":           state.project_id,
            "topic":                state.topic,
            "language":             state.language,
            "mode":                 state.mode,
            "defer_publishing":    state.defer_publishing,
            "user_id":              state.user_id,
            "ai_model":             state.ai_model,
            "blog_settings":        state.blog_settings,
            "brand_profile":        state.brand_profile,
            "research":             state.research,
            "sources":              state.sources,
            "content_intent_graph": state.content_intent_graph,
            "status":               state.status,
            "current_step":         state.current_step,
            "progress":             state.progress,
            "blog_content":         state.blog_content,
            "seo":                  state.seo,
            "cover_image_path":     state.cover_image_path,
            "cover_image_attribution": state.cover_image_attribution,
            "publish_data":         state.publish_data,
            "last_error":           state.last_error,
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    @staticmethod
    def load(project_id: str):
        path = BlogFullStateService._path(project_id)
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def load_as_state(project_id: str):
        data = BlogFullStateService.load(project_id)
        if not data:
            return None
        valid_fields = set(BlogTrackState.__dataclass_fields__.keys())
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return BlogTrackState(**filtered)
