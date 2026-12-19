"""
PodcastScriptService
--------------------
Generates a multi-host dialogue script from the Content Intent Graph,
using schema-constrained generation for reliable structured output.

Output is a JSON array of dialogue turns:
[
  {"host": 1, "line": "So today we're diving into quantum computing..."},
  {"host": 2, "line": "Right, and what most people miss is that it's not..."},
  ...
]

host is a 1-indexed integer matching position in PodcastTrackState.host_voices.
For solo (num_hosts=1) every turn has host=1.

Schema-constrained generation:
  - Ollama: grammar-constrained decoding via the "format" field (token-level)
  - Gemini: response_schema + response_mime_type="application/json"
  Both make it structurally impossible for the model to emit anything other
  than a valid JSON array of {host, line} objects.

Three-tier fallback (for older Ollama or edge cases):
  1. generate_structured (schema-constrained)  ← primary, most reliable
  2. JsonService lenient JSON parse            ← handles fences/quirks
  3. Plain-text "Host N:" line parser          ← last resort
"""

import json
import re
from services.ai_service import AIService
from services.json_service import JsonService
from services.brand_profile_service import BrandProfileService
from services.cig_accessors import key_point_evidence_label, key_point_text, narrative_sections

# Words per minute for natural conversational speech
_WPM = 130

DURATION_TURN_MAP = {
    120:  10,
    300:  24,
    600:  48,
    1200: 96,
    1800: 140,
}

STYLE_GUIDANCE = {
    "casual": (
        "Casual banter. Short punchy exchanges. Hosts react naturally, "
        "finish each other's thoughts, use informal language. "
        "Each turn 15-25 words."
    ),
    "interview": (
        "Structured interview. Host 1 asks clear questions, Host 2 gives "
        "detailed answers. Host 1 follow-up questions push deeper. "
        "Each turn 20-40 words."
    ),
    "storytelling": (
        "Narrative storytelling. Hosts build a story together. Longer turns "
        "allowed — 30-60 words. Vivid, atmospheric language is encouraged. "
        "Emotional beats matter more than speed."
    ),
    "debate": (
        "Structured debate. Hosts take opposing positions. Each challenges "
        "the other with evidence. Turns 20-35 words. Passionate but respectful."
    ),
}


def _target_turns(duration: int) -> int:
    keys = sorted(DURATION_TURN_MAP.keys())
    return DURATION_TURN_MAP[min(keys, key=lambda k: abs(k - duration))]


def _build_schema(num_hosts: int) -> dict:
    """
    Build a JSON Schema for the dialogue array.
    host enum is 1..num_hosts (ints).
    """
    host_enum = list(range(1, num_hosts + 1))
    return {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "host": {
                    "type": "integer",
                    "enum": host_enum,
                    "description": f"Host number (1-{num_hosts})",
                },
                "line": {
                    "type": "string",
                    "description": "The spoken line for this turn",
                },
            },
            "required": ["host", "line"],
            "additionalProperties": False,
        },
    }


class PodcastScriptService:

    @staticmethod
    def build(
        topic: str,
        cig: dict,
        research: str,
        duration: int,
        num_hosts: int,
        host_voices: list,
        conversation_style: str,
        ai_model: str = "cloud_ai",
        language: str = "english",
        custom_script: str = None,
        brand_profile: dict | None = None,
        include_brand_opening: bool = True,
        include_brand_closing: bool = True,
    ) -> list:
        """
        Returns a list of dialogue turns:
        [{"host": 1, "line": "..."}, {"host": 2, "line": "..."}, ...]
        """
        # Custom script path — parse it into turns directly
        if custom_script and custom_script.strip():
            turns = PodcastScriptService._parse_custom_script(custom_script, num_hosts)
            if turns:
                print(f"[PodcastScriptService] Using custom script — {len(turns)} turns")
                return turns

        target_turns = _target_turns(duration)
        target_words = int((duration / 60) * _WPM)
        style_note = STYLE_GUIDANCE.get(conversation_style, STYLE_GUIDANCE["casual"])
        brand_instructions = BrandProfileService.prompt_context(
            brand_profile, "podcast", include_opening=include_brand_opening,
            include_closing=include_brand_closing,
        )

        # Build host labels for the prompt
        host_labels = "\n".join(
            f"  Host {i + 1}: {host_voices[i].title()} voice"
            for i in range(num_hosts)
        )

        hook        = cig.get("hook", "")
        key_points  = cig.get("key_points", [])
        structure   = narrative_sections(cig)
        tone        = cig.get("tone", "conversational")
        audience    = cig.get("audience", "general audience")
        conclusion  = cig.get("conclusion", "")

        kp_text = "\n".join(
            f"- {key_point_text(kp)}{key_point_evidence_label(kp)}"
            for kp in key_points[:8]
        )
        struct_text = "\n".join(
            f"- {b['title']}: {b['intent']}"
            for b in structure[:6]
        )

        if num_hosts == 1:
            host_instructions = (
                f"This is a SOLO podcast. All turns use host=1. "
                f"The host speaks directly to the listener, as if telling a story or explaining a topic. "
                f"No dialogue partner — it is a monologue."
            )
        else:
            host_instructions = (
                f"This has {num_hosts} hosts. Alternate between them naturally.\n"
                f"Hosts:\n{host_labels}\n"
                f"Host 1 opens and closes the episode."
            )

        prompt = f"""You are writing a podcast episode script.

Topic: {topic}
Language: {language}
Tone: {tone}
Audience: {audience}
Target duration: {duration // 60} minutes
Target turns: exactly {target_turns} turns
Target total words: approximately {target_words} words

{host_instructions}

{brand_instructions}

Conversation style: {conversation_style}
Style guidance: {style_note}

Opening hook to use:
{hook}

Key points to cover (weave naturally into conversation):
{kp_text}

Narrative structure beats:
{struct_text}

Grounding status: {cig.get('grounding_status', 'legacy/unknown')}
Grounding warnings: {"; ".join(cig.get('grounding_warnings', [])) or 'None'}

Closing thought:
{conclusion}

CRITICAL RULES:
- Write EXACTLY {target_turns} dialogue turns
- host must be an integer: {list(range(1, num_hosts + 1))}
- No stage directions, no asterisks, no formatting characters inside lines
- No markdown, no headers, no bullet points inside any line
- Each line is ONLY the spoken words
- Cover all key points naturally
- Language must be {language}

Return a JSON array of objects. Each object has exactly two fields: "host" (integer) and "line" (string).
"""

        ai = AIService(ai_model)
        schema = _build_schema(num_hosts)

        # --- Strategy 1: schema-constrained generation (primary) -----------
        try:
            raw = ai.generate_structured(prompt, schema)
            turns = PodcastScriptService._parse_json_turns(raw, num_hosts, target_turns)
            if turns:
                print(f"[PodcastScriptService] Schema-constrained: {len(turns)} turns parsed")
                return turns
            print("[PodcastScriptService] Schema-constrained returned 0 turns, trying fallback")
        except Exception as e:
            print(f"[PodcastScriptService] Schema-constrained failed: {e}, trying plain generate")

        # --- Strategy 2: plain generate + lenient JSON parse ---------------
        try:
            raw = ai.generate(prompt)
            turns = PodcastScriptService._parse_json_turns(raw, num_hosts, target_turns)
            if turns:
                print(f"[PodcastScriptService] Plain generate JSON: {len(turns)} turns parsed")
                return turns
        except Exception as e:
            print(f"[PodcastScriptService] Plain JSON parse failed: {e}")
            raw = ""

        # --- Strategy 3: plain-text line parser ----------------------------
        turns = PodcastScriptService._parse_plain_text(raw, num_hosts)
        if turns:
            print(f"[PodcastScriptService] Plain-text fallback: {len(turns)} turns parsed")
            return turns

        # All strategies failed
        print(f"[PodcastScriptService] !! All strategies failed. Raw (first 500): {raw[:500]}")
        return []

    @staticmethod
    def _parse_json_turns(raw: str, num_hosts: int, target_turns: int) -> list:
        """Parse raw string into cleaned dialogue turns via JsonService."""
        try:
            parsed = JsonService.parse_json(raw)
        except Exception:
            return []

        if isinstance(parsed, dict):
            for key in ("script", "dialogue", "turns", "conversation", "episodes"):
                if isinstance(parsed.get(key), list):
                    parsed = parsed[key]
                    break
            else:
                return []

        if not isinstance(parsed, list):
            return []

        cleaned = []
        for i, turn in enumerate(parsed):
            if not isinstance(turn, dict):
                continue
            # Normalise host: accept int or string "1"/"A"/"Host 1" etc.
            raw_host = turn.get("host", 1)
            host = PodcastScriptService._normalise_host(raw_host, i, num_hosts)
            line = str(turn.get("line", turn.get("text", turn.get("content", "")))).strip()
            if line:
                cleaned.append({"host": host, "line": line})

        return cleaned

    @staticmethod
    def _parse_plain_text(raw: str, num_hosts: int) -> list:
        """
        Last-resort parser for when the model returns prose instead of JSON.
        Matches patterns like:
          Host 1: line text
          Host A: line text
          A: line text
        """
        # Map letter labels back to 1-indexed ints
        letter_map = {chr(65 + i): i + 1 for i in range(num_hosts)}  # A→1, B→2, C→3

        pattern = re.compile(
            r"(?:Host\s*)?([A-C1-3])\s*:\s*(.+?)(?=(?:Host\s*)?[A-C1-3]\s*:|$)",
            re.DOTALL | re.IGNORECASE,
        )
        turns = []
        for match in pattern.finditer(raw):
            label = match.group(1).upper()
            line = match.group(2).strip().replace("\n", " ")
            if not line:
                continue
            if label.isdigit():
                host = int(label)
            else:
                host = letter_map.get(label, 1)
            host = max(1, min(host, num_hosts))
            turns.append({"host": host, "line": line})
        return turns

    @staticmethod
    def _parse_custom_script(text: str, num_hosts: int) -> list:
        """Parse a user-supplied custom script using the plain-text parser."""
        return PodcastScriptService._parse_plain_text(text, num_hosts)

    @staticmethod
    def _normalise_host(raw_host, turn_index: int, num_hosts: int) -> int:
        """Convert any host representation to a 1-indexed int."""
        if isinstance(raw_host, int):
            return max(1, min(raw_host, num_hosts))
        if isinstance(raw_host, float):
            return max(1, min(int(raw_host), num_hosts))
        if isinstance(raw_host, str):
            s = raw_host.strip().upper()
            if s.isdigit():
                return max(1, min(int(s), num_hosts))
            # "A"→1, "B"→2, etc.
            if len(s) == 1 and s.isalpha():
                return max(1, min(ord(s) - 64, num_hosts))
        # Default: alternate hosts based on turn index
        return (turn_index % num_hosts) + 1
