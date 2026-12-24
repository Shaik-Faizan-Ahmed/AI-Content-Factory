import re


class ScriptCleaner:

    @staticmethod
    def remove_generation_preamble(script: str) -> str:
        """Remove assistant-style production notes accidentally returned as narration."""
        text = str(script or "").strip()
        if not text:
            return text

        # Anything before the first explicit scene marker is outside the script.
        marker = re.search(r"\[SCENE_\d+\]", text, flags=re.IGNORECASE)
        if marker:
            text = text[marker.start():]

        # Local models sometimes place their acknowledgement inside scene one.
        text = re.sub(
            r"^(?:\[SCENE_\d+\]\s*)?(?:okay[,!]?\s*)?(?:here(?:'s| is)\s+(?:the\s+)?(?:script|video script|30[- ]second script)\b[^\n.!?]*[.!?]?\s*)",
            lambda match: (re.match(r"^\[SCENE_\d+\]\s*", match.group(0), flags=re.IGNORECASE).group(0) if re.match(r"^\[SCENE_\d+\]\s*", match.group(0), flags=re.IGNORECASE) else ""),
            text,
            flags=re.IGNORECASE,
        )
        return text.strip()

    @staticmethod
    def clean(
        script: str
    ) -> str:

        cleaned = re.sub(
            r"\[SCENE_\d+\]\s*",
            "",
            script
        )

        return cleaned.strip()
