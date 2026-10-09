from pathlib import Path

from models.podcast_track_state import PodcastTrackState
from services.storage_service import StorageService
from services.ffmpeg_service import FFmpegService


class PodcastExportAgent:
    """
    Converts VoiceAgent's raw .wav narration into a .mp3 — the actual
    deliverable format for podcast platforms/apps. Trivial wrapper, but
    kept as its own agent (rather than inline in the workflow) to match
    the one-agent-per-stage pattern the rest of the pipeline follows.
    """

    def run(self, state: PodcastTrackState) -> PodcastTrackState:
        podcast_dir = StorageService.get_podcast_path(state.project_id)
        mp3_path = podcast_dir / "episode.mp3"

        # Prefer the raw stitched WAV; fall back to audio_path (already an
        # MP3 from PodcastVoiceAgent) so a missing WAV can't break export.
        source = state.audio_wav_path or state.audio_path
        FFmpegService.convert_to_mp3(source, mp3_path)

        state.mp3_path = str(mp3_path)
        print(f"[PodcastExportAgent] MP3 exported: {mp3_path}")
        return state
