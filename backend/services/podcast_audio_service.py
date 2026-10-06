"""
PodcastAudioService
-------------------
Synthesises a two-host dialogue script into a single MP3 file.

Process:
1. For each dialogue turn, synthesise a WAV segment using the
   appropriate host voice (Piper TTS).
2. Stitch all WAV segments sequentially into one final WAV using FFmpeg.
3. Convert the final WAV to MP3 (320kbps) via FFmpeg.
4. Keep both the raw WAV and the MP3 on disk.
"""

import wave
import subprocess
from pathlib import Path

from piper import PiperVoice

from services.storage_service import StorageService
from services.script_cleaner import ScriptCleaner

MODELS_DIR = Path(__file__).resolve().parent.parent.parent / "models" / "piper"

VOICE_MODEL_MAP = {
    "narrator":  MODELS_DIR / "en_US-lessac-medium.onnx",
    "male":      MODELS_DIR / "en-us-ryan-medium.onnx",
    "female":    MODELS_DIR / "en-us-amy-low.onnx",
    "corporate": MODELS_DIR / "en-us-danny-low.onnx",
    "energetic": MODELS_DIR / "en-us-ryan-high.onnx",
    "funny":     MODELS_DIR / "en-gb-alan-low.onnx",
}
DEFAULT_MODEL = MODELS_DIR / "en_US-lessac-medium.onnx"


class PodcastAudioService:

    def __init__(self):
        self._cache: dict = {}

    def _get_voice(self, voice_name: str) -> PiperVoice:
        key = voice_name.lower().strip()
        if key not in self._cache:
            model_path = VOICE_MODEL_MAP.get(key, DEFAULT_MODEL)
            if not model_path.exists():
                print(f"[PodcastAudioService] Model not found for '{key}', falling back to default.")
                model_path = DEFAULT_MODEL
            self._cache[key] = PiperVoice.load(str(model_path))
        return self._cache[key]

    def synthesise_dialogue(
        self,
        project_id: str,
        script: list,
        host_a_voice: str,
        host_b_voice: str,
    ) -> tuple[list, str, str]:
        """
        Synthesise each dialogue turn into its own WAV file, then stitch
        them into a final WAV and MP3.

        Returns (segment_paths, wav_path, mp3_path).
        """
        audio_dir = StorageService.get_podcast_path(project_id)
        segments_dir = audio_dir / "segments"
        segments_dir.mkdir(parents=True, exist_ok=True)

        voice_a = self._get_voice(host_a_voice)
        voice_b = self._get_voice(host_b_voice)

        segment_paths = []
        for i, turn in enumerate(script):
            host = turn.get("host", "A").upper()
            line = ScriptCleaner.clean(turn.get("line", ""))
            if not line:
                continue

            voice = voice_a if host == "A" else voice_b
            seg_path = segments_dir / f"turn_{i:04d}_{host}.wav"

            with wave.open(str(seg_path), "wb") as wav_file:
                voice.synthesize_wav(line, wav_file)

            segment_paths.append(str(seg_path))

        print(f"[PodcastAudioService] Synthesised {len(segment_paths)} segments")

        # Stitch segments → final WAV
        wav_path = str(audio_dir / "podcast.wav")
        self._stitch_wav(segment_paths, wav_path)

        # Convert WAV → MP3
        mp3_path = str(audio_dir / "podcast.mp3")
        self._wav_to_mp3(wav_path, mp3_path)

        return segment_paths, wav_path, mp3_path

    @staticmethod
    def _stitch_wav(segment_paths: list, output_path: str):
        """Concatenate WAV files using FFmpeg concat demuxer."""
        if not segment_paths:
            raise ValueError("No audio segments to stitch")

        # Write a concat list file
        list_path = Path(output_path).parent / "_concat_list.txt"
        with open(list_path, "w", encoding="utf-8") as f:
            for seg in segment_paths:
                f.write(f"file '{seg}'\n")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(list_path),
            "-c", "copy",
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg WAV stitch failed: {result.stderr}")

        list_path.unlink(missing_ok=True)
        print(f"[PodcastAudioService] WAV stitched → {output_path}")

    @staticmethod
    def _wav_to_mp3(wav_path: str, mp3_path: str):
        """Convert WAV to 320kbps MP3 via FFmpeg."""
        cmd = [
            "ffmpeg", "-y",
            "-i", wav_path,
            "-codec:a", "libmp3lame",
            "-b:a", "192k",
            mp3_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg MP3 conversion failed: {result.stderr}")
        print(f"[PodcastAudioService] MP3 saved → {mp3_path}")
