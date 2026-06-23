import json
import re

try:
    from json_repair import repair_json
    HAS_REPAIR = True
except ImportError:
    HAS_REPAIR = False


class JsonService:

    @staticmethod
    def clean_json_response(text: str) -> str:
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()

    @staticmethod
    def extract_json_block(text: str) -> str:
        match = re.search(r'(\[.*\]|\{.*\})', text, re.DOTALL)
        if match:
            return match.group(1)
        return text

    @staticmethod
    def parse_json(text: str):
        cleaned = JsonService.clean_json_response(text)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass

        extracted = JsonService.extract_json_block(cleaned)
        try:
            return json.loads(extracted)
        except json.JSONDecodeError:
            pass

        if HAS_REPAIR:
            repaired = repair_json(extracted)
            return json.loads(repaired)

        raise ValueError(
            f"Could not parse JSON from Gemini response: {text[:300]}"
        )
