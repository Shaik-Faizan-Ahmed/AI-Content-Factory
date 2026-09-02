import json
from services.ai_service import AIService
from services.json_service import JsonService
from services.cig_validator import CIGValidator


class ContentIntentGraphService:

    @staticmethod
    def build(topic: str, research: str, sources: list, ai_model: str, language: str) -> dict:
        ai = AIService(ai_model)

        prompt = f"""You are a content strategist.

Your job is to analyze research on a topic and produce a structured Content Intent Graph (CIG).
The CIG is a format-agnostic knowledge representation that will be used to generate multiple content formats:
video scripts, blog posts, social media posts, newsletters, and podcasts.

TOPIC: {topic}
LANGUAGE: {language}

RESEARCH:
{research}

SOURCES RETRIEVED:
{json.dumps(sources, ensure_ascii=False, indent=2) if sources else "None"}

Produce a Content Intent Graph as a JSON object with exactly these fields:

{{
    "topic": "the core topic exactly as given",
    "summary": "2-3 sentence plain-language overview of what this topic is about",
    "hook": "the single most compelling opening angle — the most surprising, emotional, or counterintuitive fact that grabs attention",
    "key_points": [
        {{
            "point": "a single verifiable, specific fact or insight",
            "source_url": "URL from the sources list above if this came from a source, else null",
            "importance": "high/medium/low"
        }}
    ],
    "structure": [
        {{
            "beat": "short label for this content beat (e.g. Hook, Problem, Explanation, Example, Conclusion)",
            "description": "what should be covered in this beat"
        }}
    ],
    "tone": "one of: educational, documentary, storytelling, news, motivational, conversational, persuasive",
    "audience": "description of the target audience for this content",
    "keywords": ["keyword1", "keyword2"],
    "content_warnings": [],
    "estimated_read_time_minutes": 0
}}

Rules:
- key_points: minimum 5, maximum 10. Only include facts that appear in the research above.
- structure: minimum 4 beats, maximum 8 beats. Think in terms of a narrative arc.
- keywords: minimum 8, maximum 15. Include long-tail keywords.
- Do NOT fabricate facts. If the research doesn't mention something, don't include it.
- Return ONLY valid JSON. No preamble, no explanation, no markdown fences.
"""

        response = ai.generate(prompt)
        cig = JsonService.parse_json(response)

        if not isinstance(cig, dict):
            raise ValueError(f"CIG agent returned non-dict: {type(cig)}")

        cig = CIGValidator.validate_and_repair(cig)

        cig["sources"] = sources

        return cig
