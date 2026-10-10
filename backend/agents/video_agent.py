import json
import os
import uuid
from pathlib import Path

from moviepy import (
    ImageClip,
    AudioFileClip,
    concatenate_videoclips
)

from models.project_state import ProjectState
from services.storage_service import StorageService
from services.ffmpeg_service import FFmpegService
from services.project_status_service import ProjectStatusService
from services.aspect_ratio_service import AspectRatioService

TARGET_W = 1920
TARGET_H = 1080
WORDS_PER_SECOND = 2.5
MIN_SCENE_DURATION = 3


def _duration_from_narration(narration: str) -> int:
    words = len(narration.split())
    return max(MIN_SCENE_DURATION, int(words / WORDS_PER_SECOND))


class VideoAgent:

    def run(self, state: ProjectState) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="assembling_video",
            current_step="video_assembly",
            progress=80
        )

        project_dir = StorageService.get_project_path(state.project_id)
        video_dir   = StorageService.get_video_path(state.project_id)

        target_w, target_h = AspectRatioService.dimensions(getattr(state, "aspect_ratio", "16:9"))

        scene_plan_path = project_dir / "scene_plan.json"
        with open(scene_plan_path, "r", encoding="utf-8") as f:
            scene_plan = json.load(f)

        clips = []

        for scene in scene_plan:
            scene_number = scene["scene_number"]
            duration     = scene.get("duration", 0)

            # Guard: never use a 0s duration — recalculate from narration
            if not duration or duration <= 0:
                narration = scene.get("narration", "")
                duration  = _duration_from_narration(narration)
                print(f"[VideoAgent] Scene {scene_number} had 0s duration — recalculated to {duration}s from narration")

            image_path = project_dir / "images" / f"scene_{scene_number}.png"

            if not image_path.exists():
                print(f"[VideoAgent] Missing image: {image_path} — skipping scene {scene_number}")
                continue

            try:
                clip = (
                    ImageClip(str(image_path))
                    .with_duration(duration)
                    .resized((target_w, target_h))
                )
                clips.append(clip)
                print(f"[VideoAgent] Scene {scene_number} added ({duration}s)")
            except Exception as e:
                print(f"[VideoAgent] Failed to load scene {scene_number}: {e} — skipping")
                continue

        if not clips:
            raise ValueError("No image clips found — cannot assemble video.")

        audio_path = project_dir / "audio" / "narration.wav"
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        # MoviePy otherwise puts its AAC intermediate in the process working
        # directory with a fixed basename (video_no_subsTEMP_MPY_wvf_snd.mp4).
        # Separate Celery workers therefore collide even when rendering
        # different project/format directories. Every artifact here is unique
        # per render, including retries of the same project.
        render_id = uuid.uuid4().hex
        temp_video = video_dir / f"video_no_subs_{render_id}.mp4"
        temp_audio = video_dir / f"moviepy_audio_{render_id}.m4a"
        staged_final = video_dir / f"final_video_{render_id}.mp4"
        final_video = video_dir / "final_video.mp4"

        video = concatenate_videoclips(clips, method="compose")
        audio = AudioFileClip(str(audio_path))
        video = video.with_audio(audio)

        try:
            print(f"[VideoAgent] Rendering video (render {render_id[:8]})...")
            video.write_videofile(
                str(temp_video),
                fps=24,
                codec="libx264",
                audio_codec="aac",
                temp_audiofile=str(temp_audio),
            )

            # Use whatever file SubtitleAgent actually wrote -- plain
            # subtitles.srt for Video, or captions.ass for Shorts/Reels.
            subtitle_file = Path(state.subtitle_path) if state.subtitle_path else (project_dir / "subtitles" / "subtitles.srt")

            if state.subtitles and subtitle_file.exists():
                print("[VideoAgent] Burning subtitles...")
                FFmpegService.burn_subtitles(temp_video, subtitle_file, staged_final)
            else:
                print("[VideoAgent] Subtitles disabled or unavailable — skipping.")
                os.replace(temp_video, staged_final)

            # Publish only a complete render. A failed FFmpeg operation does
            # not truncate another worker's final output.
            os.replace(staged_final, final_video)
        finally:
            # MoviePy clips hold file handles on Windows; close all of them
            # before cleanup so independent Celery renders do not lock files.
            try:
                video.close()
            except Exception:
                pass
            try:
                audio.close()
            except Exception:
                pass
            for clip in clips:
                try:
                    clip.close()
                except Exception:
                    pass
            for artifact in (temp_audio, temp_video, staged_final):
                try:
                    artifact.unlink(missing_ok=True)
                except OSError as exc:
                    print(f"[VideoAgent] Could not remove temporary render file {artifact.name}: {exc}")

        state.video_path = str(final_video)

        ProjectStatusService.update(
            project_id=state.project_id,
            status="video_ready",
            current_step="video_review",
            progress=85
        )

        print(f"[VideoAgent] Video saved: {final_video}")
        return state
