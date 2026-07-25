import os
import json
import urllib.request
import urllib.error

from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH)


class OllamaService:
    """
    Talks to a locally running Ollama server (https://ollama.com).

    No extra pip dependency required — uses urllib from the standard
    library so this works the moment Ollama itself is installed and
    running, with nothing extra to `pip install`.

    Setup on the machine running the backend:
        1. Install Ollama: https://ollama.com/download
        2. Pull a model:    ollama pull llama3.1
        3. Ollama runs its own local server automatically on
           http://localhost:11434 — no need to "start" anything else.

    Configurable via .env:
        OLLAMA_BASE_URL   (default: http://localhost:11434)
        OLLAMA_MODEL      (default: llama3.1)
    """

    def __init__(self):
        self.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        self.model = os.getenv("OLLAMA_MODEL", "llama3.1")

    def generate(self, prompt: str, timeout: int = 180) -> str:
        url = f"{self.base_url}/api/generate"

        payload = json.dumps({
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": 4096,   # prevent truncation of long JSON outputs
                "temperature": 0.3,    # lower temp = more consistent structured output
            },
        }).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = json.loads(response.read().decode("utf-8"))

        except urllib.error.URLError as e:
            raise ConnectionError(
                f"Could not reach Ollama at {self.base_url}. "
                f"Is Ollama installed and running, and has the model "
                f"'{self.model}' been pulled (`ollama pull {self.model}`)? "
                f"Original error: {e}"
            )

        text = (body.get("response") or "").strip()

        if not text:
            raise ValueError("Ollama returned an empty response.")

        return text

    def is_reachable(self) -> bool:
        try:
            request = urllib.request.Request(f"{self.base_url}/api/tags", method="GET")
            with urllib.request.urlopen(request, timeout=4):
                return True
        except Exception:
            return False
