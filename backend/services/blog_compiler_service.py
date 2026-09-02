import json
from services.ai_service import AIService
from services.json_service import JsonService


class BlogCompilerService:
    """
    Format compiler #2 for the Content Intent Graph. Consumes the same CIG
    the video track's script/SEO agents consume, but produces an entirely
    different output shape (long-form blog article instead of narration).
    This is the piece that proves the CIG is actually format-agnostic,
    rather than just a better-structured input for the one format that
    already existed.
    """

    @staticmethod
    def build(topic: str, cig: dict, research: str, ai_model: str, language: str) -> dict:
        ai = AIService(ai_model)

        if cig and cig.get("key_points"):
            key_points_text = "\n".join([
                f"- {kp.get('point', '')} [importance: {kp.get('importance', 'medium')}]"
                for kp in cig.get("key_points", [])
            ])
            structure_text = "\n".join([
                f"{i+1}. {beat.get('beat', '')}: {beat.get('description', '')}"
                for i, beat in enumerate(cig.get("structure", []))
            ])
            content_context = f"""CONTENT INTENT GRAPH (structured content intelligence — use this as your primary source):

Topic: {cig.get('topic', topic)}
Summary: {cig.get('summary', '')}
Hook: {cig.get('hook', '')}
Audience: {cig.get('audience', '')}
Tone: {cig.get('tone', '')}

Key Points (ONLY use facts from this list — do not fabricate):
{key_points_text}

Narrative Structure to Follow:
{structure_text}

Keywords to work in naturally: {", ".join(cig.get("keywords", []))}"""
        else:
            content_context = f"Research (use this as your factual source of truth):\n{research}"

        prompt = f"""You are a professional blog writer and SEO copywriter.

Language: {language}
Topic: {topic}

{content_context}

Write a complete, publish-ready blog post based on the content above.

Rules:
- Only use facts present in the Key Points / research above. Do not fabricate.
- Use clear section headings that follow the narrative structure given.
- Written in {language}.
- Engaging opening paragraph built around the hook.
- 600-1000 words.

Return ONLY valid JSON with exactly these fields:

{{
    "title": "compelling blog title, max 70 characters",
    "meta_description": "SEO meta description, 120-160 characters",
    "body": "the full blog post in Markdown, including ## headings",
    "tags": ["tag1", "tag2"]
}}

Return ONLY valid JSON. No markdown fences, no preamble.
"""

        response = ai.generate(prompt)
        blog = JsonService.parse_json(response)

        if isinstance(blog, list):
            # Local/small LLMs frequently wrap the response in a JSON array.
            # Try several recovery strategies before giving up.
            if len(blog) == 1 and isinstance(blog[0], dict):
                # Single-item array wrapping the actual object
                blog = blog[0]
            elif blog and all(isinstance(item, dict) for item in blog):
                # Multiple dicts — merge them (fields split across items)
                merged = {}
                for item in blog:
                    merged.update(item)
                blog = merged
            elif blog and isinstance(blog[0], str):
                # Array of strings — re-join and try parsing again
                rejoined = " ".join(blog)
                try:
                    blog = JsonService.parse_json(rejoined)
                except Exception:
                    blog = {}
            else:
                blog = {}

        if not isinstance(blog, dict):
            raise ValueError(f"Blog compiler returned non-dict: {type(blog)}")

        required_keys = ["title", "meta_description", "body", "tags"]
        for key in required_keys:
            if key not in blog:
                blog[key] = [] if key == "tags" else ""

        if not isinstance(blog.get("tags"), list):
            blog["tags"] = []

        # ── Body recovery ────────────────────────────────────────────────────
        # Ollama frequently breaks the JSON mid-string inside the "body" value
        # (unescaped newlines / quotes). json_repair salvages the structure but
        # leaves body="" while the actual content ends up spread across random
        # top-level keys. Detect that and stitch the spilled content back together.
        if not blog.get("body"):
            known_keys = {"title", "meta_description", "body", "tags"}
            spilled = [
                f"{v}" for k, v in blog.items()
                if k not in known_keys and isinstance(v, str) and len(v) > 20
            ]
            if spilled:
                blog["body"] = "\n\n".join(spilled)
                print(f"[BlogCompilerService] Recovered spilled body content ({len(blog['body'])} chars) from {len(spilled)} fragment(s).")

        return blog
