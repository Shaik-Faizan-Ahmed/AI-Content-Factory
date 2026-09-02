import json
from services.ai_service import AIService
from services.json_service import JsonService
from services.storage_service import StorageService


class SEOService:

    @staticmethod
    def generate(state) -> dict:
        ai  = AIService(state.ai_model)
        cig = getattr(state, "content_intent_graph", {})

        if cig and cig.get("keywords"):
            keywords_hint  = ", ".join(cig.get("keywords", []))
            audience_hint  = cig.get("audience", "")
            summary_hint   = cig.get("summary", "")
            hook_hint      = cig.get("hook", "")
            cig_context    = f"""Content Intent Graph (use for SEO optimization):
Summary: {summary_hint}
Hook: {hook_hint}
Audience: {audience_hint}
Keywords already identified: {keywords_hint}"""
        else:
            cig_context = f"Script excerpt:\n{state.script[:500]}"

        prompt = f"""You are a YouTube SEO expert.

Create SEO metadata for a YouTube video.

Topic: {state.topic}
Language: {state.language}
Video Type: {state.video_type}

{cig_context}

Return ONLY valid JSON with exactly these fields:

{{
    "title": "compelling YouTube title, max 70 chars, includes primary keyword",
    "description": "YouTube description, 150-300 words, includes keywords naturally, ends with CTA",
    "tags": ["tag1", "tag2"],
    "category": "YouTube category name",
    "hashtags": ["#hashtag1", "#hashtag2"]
}}

Rules:
- title: max 70 characters, front-load the keyword, make it click-worthy
- tags: minimum 10, maximum 20, mix of broad and long-tail
- hashtags: exactly 5, most relevant to the topic
- All text in {state.language}
- Return ONLY valid JSON, no markdown fences, no explanation
"""

        response = ai.generate(prompt)
        seo_data = JsonService.parse_json(response)

        if not isinstance(seo_data, dict):
            seo_data = {
                "title":       state.topic,
                "description": state.research[:300] if state.research else "",
                "tags":        cig.get("keywords", []) if cig else [],
                "category":    "Education",
                "hashtags":    [],
            }

        seo_dir  = StorageService.get_seo_path(state.project_id)
        seo_file = seo_dir / "seo.json"
        with open(seo_file, "w", encoding="utf-8") as f:
            json.dump(seo_data, f, indent=4, ensure_ascii=False)

        return seo_data
