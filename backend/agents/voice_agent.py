from pathlib import Path
import wave

from piper import PiperVoice

from models.project_state import ProjectState
from services.storage_service import StorageService
from services.script_cleaner import ScriptCleaner
from services.project_status_service import ProjectStatusService
from services.project_state_service import ProjectStateService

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


class VoiceAgent:

    def __init__(self):
        self._cache = {}

    def _get_voice(self, voice_name: str) -> PiperVoice:
        key = voice_name.lower().strip()
        if key not in self._cache:
            model_path = VOICE_MODEL_MAP.get(key, DEFAULT_MODEL)
            if not model_path.exists():
                print(f"[VoiceAgent] Model not found for '{key}', falling back to default.")
                model_path = DEFAULT_MODEL
            self._cache[key] = PiperVoice.load(str(model_path))
        return self._cache[key]

    def run(self, state: ProjectState) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="generating_voice",
            current_step="voice_generation",
            progress=65
        )

        voice = self._get_voice(state.voice)
        cleaned_script = ScriptCleaner.clean(state.script)
        audio_dir = StorageService.get_audio_path(state.project_id)
        output_path = audio_dir / "narration.wav"

        with wave.open(str(output_path), "wb") as wav_file:
            voice.synthesize_wav(cleaned_script, wav_file)

        # Scene timing starts as an estimate from text. Align it to the actual
        # generated speech so a longer script (including required brand lines)
        # is not cut off at the selected target duration and subtitles stay in sync.
        if state.scene_plan:
            with wave.open(str(output_path), "rb") as wav_file:
                sample_rate = wav_file.getframerate()
                actual_duration = wav_file.getnframes() / sample_rate if sample_rate else 0
            planned_duration = sum(max(0.0, float(scene.get("duration", 0) or 0)) for scene in state.scene_plan)
            if actual_duration > 0 and planned_duration > 0:
                ratio = actual_duration / planned_duration
                for scene in state.scene_plan:
                    scene["duration"] = round(max(0.1, float(scene.get("duration", 0) or 0) * ratio), 3)
                drift = round(actual_duration - sum(scene["duration"] for scene in state.scene_plan), 3)
                state.scene_plan[-1]["duration"] = round(state.scene_plan[-1]["duration"] + drift, 3)
                ProjectStateService.save_scene_plan(state.project_id, state.scene_plan)
                print(f"[VoiceAgent] Scene timing aligned to speech: {actual_duration:.2f}s")

        state.audio_path = str(output_path)
        print(f"Audio saved: {output_path} (voice: {state.voice})")
        return state
