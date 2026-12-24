import json
from services.storage_service import StorageService
from models.social_posts_track_state import SocialPostsTrackState


class SocialPostsFullStateService:
    @staticmethod
    def _path(project_id: str):
        return StorageService.get_project_path(project_id) / "social_posts_state.json"

    @staticmethod
    def save(state: SocialPostsTrackState):
        with open(SocialPostsFullStateService._path(state.project_id), "w", encoding="utf-8") as f:
            json.dump(state.__dict__, f, indent=2, ensure_ascii=False)

    @staticmethod
    def load(project_id: str):
        path = SocialPostsFullStateService._path(project_id)
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def load_as_state(project_id: str):
        data = SocialPostsFullStateService.load(project_id)
        if not data:
            return None
        valid = set(SocialPostsTrackState.__dataclass_fields__)
        return SocialPostsTrackState(**{k: v for k, v in data.items() if k in valid})
