from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from pathlib import Path
import wave
import tempfile
import os

from api.dependencies import get_current_user
from models.db_models import User
from piper import PiperVoice

router = APIRouter(prefix="/voice", tags=["voice"])

MODELS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "models" / "piper"

VOICE_MODEL_MAP = {
    "narrator":  MODELS_DIR / "en_US-lessac-medium.onnx",
    "male":      MODELS_DIR / "en-us-ryan-medium.onnx",
    "female":    MODELS_DIR / "en-us-amy-low.onnx",
    "corporate": MODELS_DIR / "en-us-danny-low.onnx",
    "energetic": MODELS_DIR / "en-us-ryan-high.onnx",
    "funny":     MODELS_DIR / "en-gb-alan-low.onnx",
}

DEFAULT_MODEL = MODELS_DIR / "en_US-lessac-medium.onnx"

PREVIEW_TEXT = {
    "narrator":  "Welcome. In this video, we explore one of the most fascinating topics in the known universe.",
    "male":      "Hey, what's up everyone. Let's dive straight into today's topic, no time to waste.",
    "female":    "Hi there! Today we're going to talk about something really exciting. Let's get started.",
    "corporate": "Good morning. Today's presentation will cover key insights and strategic recommendations.",
    "energetic": "Let's GO! This is absolutely incredible and you are NOT ready for what we're about to cover!",
    "funny":     "Right then, gather round. I promise this will be at least mildly interesting. No guarantees.",
}

_voice_cache = {}


def _get_voice(voice_name: str) -> PiperVoice:
    key = voice_name.lower().strip()
    if key not in _voice_cache:
        model_path = VOICE_MODEL_MAP.get(key, DEFAULT_MODEL)
        if not model_path.exists():
            model_path = DEFAULT_MODEL
        _voice_cache[key] = PiperVoice.load(str(model_path))
    return _voice_cache[key]


@router.get("/preview/{voice_name}")
def preview_voice(
    voice_name: str,
    current_user: User = Depends(get_current_user),
):
    key = voice_name.lower().strip()
    if key not in VOICE_MODEL_MAP:
        raise HTTPException(status_code=400, detail=f"Unknown voice: {voice_name}")

    text = PREVIEW_TEXT.get(key, "Hello, this is a voice preview.")

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()

    try:
        voice = _get_voice(key)
        with wave.open(tmp.name, "wb") as wav_file:
            voice.synthesize_wav(text, wav_file)
    except Exception as e:
        os.unlink(tmp.name)
        raise HTTPException(status_code=500, detail=f"Voice synthesis failed: {e}")

    return FileResponse(
        tmp.name,
        media_type="audio/wav",
        filename=f"preview_{key}.wav",
        background=None,
    )
