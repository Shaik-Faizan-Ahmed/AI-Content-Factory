import json
from dataclasses import asdict
from services.storage_service import StorageService
from models.podcast_track_state import PodcastTrackState


class PodcastFullStateService:
    """
    Mirrors BlogFullStateService -- keyed by the real project id directly,
    same as PodcastTrackState.project_id itself (no parent-id split, since
    Podcast has no Video-agent-reuse collision risk the way Social does).

    save() serialises every dataclass field via asdict(), so adding a field
    to PodcastTrackState can never again be silently missed (or crash) here
    the way a hand-written field whitelist did.
    """

    @staticmethod
    def _path(project_id: str):
        project_dir = StorageService.get_project_path(project_id)
        return project_dir / "podcast_state.json"

    @staticmethod
    def save(state: PodcastTrackState):
        path = PodcastFullStateService._path(state.project_id)
        data = asdict(state)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    @staticmethod
    def load(project_id: str):
        path = PodcastFullStateService._path(project_id)
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def load_as_state(project_id: str):
        data = PodcastFullStateService.load(project_id)
        if not data:
            return None
        valid_fields = set(PodcastTrackState.__dataclass_fields__.keys())
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return PodcastTrackState(**filtered)
