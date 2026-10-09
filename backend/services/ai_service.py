from services.gemini_service import GeminiService
from services.ollama_service import OllamaService


class AIService:

    def __init__(self, ai_model: str = "cloud_ai"):
        self.ai_model = ai_model
        self._gemini = None
        self._ollama = None

    def _get_gemini(self) -> GeminiService:
        if not self._gemini:
            self._gemini = GeminiService()
        return self._gemini

    def _get_ollama(self) -> OllamaService:
        if not self._ollama:
            self._ollama = OllamaService()
        return self._ollama

    def generate(self, prompt: str) -> str:
        if self.ai_model == "local_ai":
            return self._try_local_then_cloud(prompt)
        else:
            return self._try_cloud_then_local(prompt)

    def generate_structured(self, prompt: str, schema: dict) -> str:
        """
        Schema-constrained structured generation.
        Routes to Ollama grammar-constrained decoding or Gemini response_schema
        depending on ai_model setting. Falls back to plain generate() if
        schema mode is unavailable (older Ollama, API limitation, etc.).
        """
        if self.ai_model == "local_ai":
            return self._try_local_structured_then_cloud(prompt, schema)
        else:
            return self._try_cloud_structured_then_local(prompt, schema)

    def _try_local_then_cloud(self, prompt: str) -> str:
        try:
            print("[AIService] Using Local AI (Ollama)...")
            return self._get_ollama().generate(prompt)
        except Exception as e:
            print(f"[AIService] Ollama failed: {e} — falling back to Gemini (one attempt only).")
        try:
            return self._get_gemini().generate(prompt)
        except Exception as e:
            raise RuntimeError(
                f"Both Local AI (Ollama) and Cloud AI (Gemini) failed. "
                f"Last error: {e}"
            )

    def _try_cloud_then_local(self, prompt: str) -> str:
        try:
            print("[AIService] Using Cloud AI (Gemini)...")
            return self._get_gemini().generate(prompt)
        except Exception as e:
            print(f"[AIService] Gemini failed: {e} — falling back to Ollama (one attempt only).")
        try:
            return self._get_ollama().generate(prompt)
        except Exception as e:
            raise RuntimeError(
                f"Both Cloud AI (Gemini) and Local AI (Ollama) failed. "
                f"Last error: {e}"
            )

    def _try_local_structured_then_cloud(self, prompt: str, schema: dict) -> str:
        try:
            print("[AIService] Using Local AI (Ollama) — schema-constrained mode...")
            return self._get_ollama().generate_structured(prompt, schema)
        except Exception as e:
            print(f"[AIService] Ollama structured failed: {e} — falling back to Gemini.")
        try:
            return self._get_gemini().generate_structured(prompt, schema)
        except Exception as e:
            raise RuntimeError(
                f"Both Local AI and Cloud AI structured generation failed. Last error: {e}"
            )

    def _try_cloud_structured_then_local(self, prompt: str, schema: dict) -> str:
        try:
            print("[AIService] Using Cloud AI (Gemini) — schema-constrained mode...")
            return self._get_gemini().generate_structured(prompt, schema)
        except Exception as e:
            print(f"[AIService] Gemini structured failed: {e} — falling back to Ollama.")
        try:
            return self._get_ollama().generate_structured(prompt, schema)
        except Exception as e:
            raise RuntimeError(
                f"Both Cloud AI and Local AI structured generation failed. Last error: {e}"
            )
