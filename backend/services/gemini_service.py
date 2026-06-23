import os
import time
import re

from pathlib import Path

import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH)


class GeminiService:

    def __init__(self):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("GEMINI_API_KEY not found.")

        genai.configure(api_key=api_key)

        self.model = genai.GenerativeModel("gemini-2.5-flash")

    def generate(self, prompt: str, max_retries: int = 5) -> str:

        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(prompt)
                return response.text

            except ResourceExhausted as e:
                wait = self._parse_retry_delay(str(e))
                if attempt < max_retries - 1:
                    print(f"Gemini rate limit hit. Waiting {wait}s before retry {attempt + 1}/{max_retries - 1}...")
                    time.sleep(wait)
                else:
                    raise

    @staticmethod
    def _parse_retry_delay(error_message: str) -> int:
        match = re.search(r"retry in (\d+)", error_message, re.IGNORECASE)
        if match:
            return int(match.group(1)) + 2
        return 60
