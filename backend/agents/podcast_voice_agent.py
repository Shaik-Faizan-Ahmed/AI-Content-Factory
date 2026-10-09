from models.podcast_track_state import PodcastTrackState
from services.podcast_audio_service import PodcastAudioService
from services.format_track_service import FormatTrackService


class PodcastVoiceAgent:

    def __init__(self):
        self._audio_service = PodcastAudioService()

    def run(self, state: PodcastTrackState) -> PodcastTrackState:
        FormatTrackService.update(
            project_id=state.project_id,
            format="podcast",
            status="synthesising_audio",
            current_step="podcast_voice",
            progress=70,
        )

        print(
            f"[PodcastVoiceAgent] Synthesising {len(state.script)} turns "
            f"(voices: {', '.join(state.host_voices)})"
        )

        segment_paths, wav_path, mp3_path = self._audio_service.synthesise_dialogue(
            project_id=state.project_id,
            script=state.script,
            host_voices=state.host_voices,
        )

        state.audio_segments = segment_paths
        state.audio_wav_path = wav_path
        state.audio_path = mp3_path

        print(f"[PodcastVoiceAgent] Audio ready — MP3: {mp3_path}")
        return state
