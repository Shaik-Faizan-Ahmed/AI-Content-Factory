import os
import time
import re

from pathlib import Path
from dotenv import load_dotenv

from google import genai
from google.genai import errors as genai_errors

from services.ollama_service import OllamaService

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH)


class GeminiService:

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        self.available = bool(api_key)
        if self.available:
            self.client = genai.Client(api_key=api_key)
        else:
            print("GEMINI_API_KEY not set — Cloud AI disabled. Using Local AI (Ollama).")

    def generate(self, prompt: str, max_retries: int = 5) -> str:
        if self.available:
            try:
                return self._generate_with_gemini(prompt, schema=None, max_retries=max_retries)
            except Exception as e:
                print(f"Gemini (Cloud AI) failed: {e}. Falling back to Local AI (Ollama)...")
        else:
            print("Cloud AI unavailable — using Local AI (Ollama)...")
        try:
            return OllamaService().generate(prompt)
        except Exception as ollama_error:
            raise RuntimeError(
                f"Both Cloud AI (Gemini) and Local AI (Ollama) failed. "
                f"Local AI error: {ollama_error}"
            )

    def generate_structured(self, prompt: str, schema: dict, max_retries: int = 5) -> str:
        """
        Schema-constrained generation via Gemini response_schema.
        Falls back to OllamaService.generate_structured on failure.
        """
        if self.available:
            try:
                return self._generate_with_gemini(prompt, schema=schema, max_retries=max_retries)
            except Exception as e:
                print(f"Gemini structured generation failed: {e}. Falling back to Ollama...")
        else:
            print("Cloud AI unavailable — using Local AI (Ollama)...")
        try:
            return OllamaService().generate_structured(prompt, schema)
        except Exception as ollama_error:
            raise RuntimeError(
                f"Both Cloud AI (Gemini) and Local AI (Ollama) structured generation failed. "
                f"Last error: {ollama_error}"
            )

    def _generate_with_gemini(self, prompt: str, schema, max_retries: int) -> str:
        from google.genai import types as genai_types
        for attempt in range(max_retries):
            try:
                if schema is not None:
                    response = self.client.models.generate_content(
                        model="gemini-2.0-flash",
                        contents=prompt,
                        config=genai_types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=schema,
                        ),
                    )
                else:
                    response = self.client.models.generate_content(
                        model="gemini-2.0-flash",
                        contents=prompt,
                    )
                return response.text
            except genai_errors.ClientError as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    wait = self._parse_retry_delay(str(e))
                    if attempt < max_retries - 1:
                        print(f"Gemini rate limit hit. Waiting {wait}s before retry {attempt + 1}/{max_retries - 1}...")
                        time.sleep(wait)
                    else:
                        raise
                else:
                    raise

    @staticmethod
    def _parse_retry_delay(error_message: str) -> int:
        match = re.search(r"retry in (\d+)", error_message, re.IGNORECASE)
        if match:
            return int(match.group(1)) + 2
        return 60
