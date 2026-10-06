import json
from services.storage_service import StorageService
from models.podcast_track_state import PodcastTrackState


class PodcastFullStateService:
    """
    Mirrors BlogFullStateService -- keyed by the real project id directly,
    same as PodcastTrackState.project_id itself (no parent-id split, since
    Podcast has no Video-agent-reuse collision risk the way Social does).
    """

    @staticmethod
    def _path(project_id: str):
        project_dir = StorageService.get_project_path(project_id)
        return project_dir / "podcast_state.json"

    @staticmethod
    def save(state: PodcastTrackState):
        path = PodcastFullStateService._path(state.project_id)
        data = {
            "project_id":           state.project_id,
            "topic":                state.topic,
            "video_type":           state.video_type,
            "duration":             state.duration,
            "language":             state.language,
            "mode":                 state.mode,
            "user_id":              state.user_id,
            "ai_model":             state.ai_model,
            "image_source":         state.image_source,
            "host_a_voice":         state.host_a_voice,
            "host_b_voice":         state.host_b_voice,
            "status":               state.status,
            "current_step":         state.current_step,
            "progress":             state.progress,
            "research":             state.research,
            "sources":              state.sources,
            "content_intent_graph": state.content_intent_graph,
            "script":               state.script,
            "episode_title":        state.episode_title,
            "episode_description":  state.episode_description,
            "audio_segments":       state.audio_segments,
            "audio_wav_path":       state.audio_wav_path,
            "audio_path":           state.audio_path,
            "mp3_path":             state.mp3_path,
            "thumbnail_paths":      state.thumbnail_paths,
            "seo_data":             state.seo_data,
            "publish_data":         state.publish_data,
            "last_error":           state.last_error,
        }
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
