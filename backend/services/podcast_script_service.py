"""
PodcastScriptService
--------------------
Generates a two-host dialogue script from the Content Intent Graph.

Output is a JSON list of dialogue turns:
[
  {"host": "A", "line": "So today we're diving into quantum computing..."},
  {"host": "B", "line": "Right, and what most people miss is that it's not just faster..."},
  ...
]

Script length is calibrated to the target duration:
  ~130 words/min conversational speech  →  words_per_turn * turns ≈ target_words
"""

import json
import re
from services.ai_service import AIService
from services.json_service import JsonService


# words per minute for natural conversational speech
_WPM = 130

# rough words per dialogue turn (short, punchy exchanges)
_WORDS_PER_TURN = 25

DURATION_TURN_MAP = {
    120:  10,   # 2 min  — ~10 turns
    300:  24,   # 5 min  — ~24 turns
    600:  48,   # 10 min — ~48 turns
    1200: 96,   # 20 min — ~96 turns
    1800: 140,  # 30 min — ~140 turns
}

def _target_turns(duration: int) -> int:
    """Return closest turn count for the given duration in seconds."""
    keys = sorted(DURATION_TURN_MAP.keys())
    closest = min(keys, key=lambda k: abs(k - duration))
    return DURATION_TURN_MAP[closest]


class PodcastScriptService:

    @staticmethod
    def build(
        topic: str,
        cig: dict,
        research: str,
        duration: int,
        ai_model: str = "cloud_ai",
        language: str = "english",
    ) -> list:
        """
        Returns a list of dialogue turns:
        [{"host": "A", "line": "..."}, {"host": "B", "line": "..."}, ...]
        """
        target_turns = _target_turns(duration)
        target_words = int((duration / 60) * _WPM)

        hook        = cig.get("hook", "")
        key_points  = cig.get("key_points", [])
        structure   = cig.get("structure", cig.get("sections", []))
        tone        = cig.get("tone", "conversational")
        audience    = cig.get("audience", "general audience")
        conclusion  = cig.get("conclusion", "")

        kp_text = "\n".join(
            f"- {kp['point'] if isinstance(kp, dict) else kp}"
            for kp in key_points[:8]
        )

        struct_text = "\n".join(
            f"- {b['beat'] if isinstance(b, dict) else b}"
            for b in structure[:6]
        )

        prompt = f"""You are writing a podcast episode script for two hosts — Host A and Host B.

Topic: {topic}
Target language: {language}
Tone: {tone}
Audience: {audience}
Target duration: {duration // 60} minutes
Target turns: exactly {target_turns} turns total (alternating A/B)
Target total words: approximately {target_words} words

Opening hook to use:
{hook}

Key points to cover (weave naturally into conversation):
{kp_text}

Narrative structure beats:
{struct_text}

Closing thought:
{conclusion}

RULES:
- Write EXACTLY {target_turns} dialogue turns, alternating HOST A and HOST B
- Each turn is 20-30 words — short, natural, conversational
- No stage directions, no asterisks, no formatting characters
- Hosts refer to each other naturally ("Right", "Exactly", "That's interesting")
- Host A opens and closes the episode
- Cover all key points naturally through conversation
- Do NOT use markdown, headers, or bullet points inside lines
- Language must be {language}

Respond with ONLY a valid JSON array. No preamble, no explanation, no markdown fences.
Each element: {{"host": "A" or "B", "line": "the spoken line"}}

Example of correct format:
[
  {{"host": "A", "line": "Welcome back to the show. Today we are talking about something that is reshaping science."}},
  {{"host": "B", "line": "Quantum computing. And I think the first thing people get wrong is thinking it is just a faster computer."}}
]"""

        ai = AIService(ai_model)
        raw = ai.generate(prompt)

        return PodcastScriptService._parse(raw, target_turns)

    @staticmethod
    def _parse(raw: str, target_turns: int) -> list:
        """Parse LLM output into a clean list of dialogue turns."""
        # Strip markdown fences if present
        raw = re.sub(r"```(?:json)?", "", raw).strip().rstrip("`").strip()

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            # Try to extract a JSON array from within the response
            match = re.search(r"\[.*\]", raw, re.DOTALL)
            if match:
                try:
                    parsed = json.loads(match.group())
                except Exception:
                    parsed = []
            else:
                parsed = []

        if not isinstance(parsed, list):
            if isinstance(parsed, dict):
                # Some models wrap in {"script": [...]}
                for key in ("script", "dialogue", "turns", "conversation"):
                    if isinstance(parsed.get(key), list):
                        parsed = parsed[key]
                        break
                else:
                    parsed = []
            else:
                parsed = []

        # Normalise each turn
        cleaned = []
        for turn in parsed:
            if not isinstance(turn, dict):
                continue
            host = str(turn.get("host", "A")).upper().strip()
            if host not in ("A", "B"):
                host = "A" if len(cleaned) % 2 == 0 else "B"
            line = str(turn.get("line", turn.get("text", turn.get("content", "")))).strip()
            if line:
                cleaned.append({"host": host, "line": line})

        print(f"[PodcastScriptService] Parsed {len(cleaned)} turns (target {target_turns})")
        return cleaned
