from pathlib import Path
import wave

from piper import PiperVoice

from models.project_state import ProjectState
from services.storage_service import StorageService
from services.script_cleaner import ScriptCleaner
from services.project_status_service import ProjectStatusService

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

        state.audio_path = str(output_path)
        print(f"Audio saved: {output_path} (voice: {state.voice})")
        return state
