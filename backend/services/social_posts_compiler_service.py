import json
import re
from services.ai_service import AIService
from services.json_service import JsonService


class SocialPostsCompilerService:
    SCHEMA = {
        "type": "object",
        "properties": {
            "posts": {"type": "array", "items": {
                "type": "object",
                "properties": {
                    "platform": {"type": "string"},
                    "format": {"type": "string"},
                    "title": {"type": "string"},
                    "caption": {"type": "string"},
                    "hashtags": {"type": "array", "items": {"type": "string"}},
                    "slides": {"type": "array", "items": {
                        "type": "object", "properties": {
                            "heading": {"type": "string"}, "body": {"type": "string"}
                        }, "required": ["heading", "body"], "additionalProperties": False
                    }},
                    "thread_posts": {"type": "array", "items": {"type": "string"}},
                    "source_refs": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["platform", "format", "title", "caption", "hashtags", "slides", "thread_posts", "source_refs"],
                "additionalProperties": False
            }}
        }, "required": ["posts"], "additionalProperties": False
    }

    @staticmethod
    def _clean_visible_text(value):
        """Keep internal retrieval IDs out of copy users may publish."""
        text = str(value or "")
        text = re.sub(r"\s*(?:source|sources)\s*:\s*\[?src_[a-zA-Z0-9_-]+\]?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\[src_[a-zA-Z0-9_-]+\]", "", text, flags=re.IGNORECASE)
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r"\s+([,.!?])", r"\1", text)
        return text.strip()

    @staticmethod
    def build(state):
        settings = state.settings or {}
        profile = state.brand_profile or {}
        brand_social = profile.get("social", {}) if isinstance(profile, dict) else {}
        brand_social = brand_social if isinstance(brand_social, dict) else {}
        count = max(1, min(5, int(settings.get("post_count", 1) or 1)))
        platforms = settings.get("platforms") or ["linkedin"]
        total_drafts = count * len(platforms)
        custom_hashtags = settings.get("custom_hashtags") or []
        post_type = settings.get("post_type", "single")
        cta = settings.get("cta", "none")
        custom = settings.get("custom_instructions", "")
        length_guidance = {
            "short": "Keep a single caption around 30–70 words; make thread entries brief.",
            "standard": "Aim for about 70–140 words for a single caption; give each thread entry one clear idea.",
            "detailed": "Aim for about 140–250 words for a single caption, while respecting the selected platform's practical limits.",
        }.get(settings.get("length", "standard"), "Use a standard, platform-appropriate length.")
        cta_guidance = {
            "none": "Do not add a call to action.",
            "read_blog": "Invite the reader to read the related blog, without inventing a URL.",
            "watch_video": "Invite the reader to watch the related video, without inventing a URL.",
            "listen_podcast": "Invite the reader to listen to the related podcast, without inventing a URL.",
            "custom": "Follow the user's requested CTA in the additional instructions.",
        }.get(cta, "Do not add a call to action.")
        source_context = "\n".join(
            f"[{src.get('id','')}] {src.get('title','')} | {src.get('url','')} | {src.get('snippet','')}"
            for src in (state.sources or []) if isinstance(src, dict)
        )[:10000]
        context = json.dumps(state.content_intent_graph or {}, ensure_ascii=False)[:12000]
        prompt = f"""Create {total_drafts} publish-ready social post draft(s), exactly {count} for EACH selected platform, from the project below.
Topic: {state.topic}
Language: {state.language}
Selected platforms: {', '.join(platforms)}
Requested post type: {post_type} (single, carousel, thread, or caption)
Length: {settings.get('length','standard')} — {length_guidance}
Content approach: {settings.get('approach','explain')}
CTA: {cta_guidance}
Hashtag mode: {settings.get('hashtag_mode','suggest')}
Required custom hashtags: {', '.join(custom_hashtags) if custom_hashtags else 'None'}
User instructions: {custom or 'None'}
Brand profile guidance: {json.dumps(brand_social, ensure_ascii=False)}
Shared research notes (use as helpful context, not as an exclusive knowledge boundary):\n{state.research[:14000]}
Project content plan: {context}
Source catalog for traceability: {source_context}

Create platform-appropriate drafts. Do not duplicate the same copy across platforms. A carousel must have 4-8 concise slides with a clear sequence. A thread must have 3-8 connected thread_posts and a useful opening. For single/caption, put the publishable copy in caption. Keep source_refs to source IDs from the catalog that informed factual claims. Do not fabricate source IDs. If none apply, use an empty list. Never put source IDs, bracketed references, or source labels such as 'Source:' in title, caption, slide text, thread text, or hashtags; citations belong only in source_refs. Include hashtags only when hashtag_mode is suggest or custom; if custom, use the user's provided custom hashtags from instructions. Do not include markdown code fences."""
        raw = AIService(state.ai_model).generate_structured(prompt, SocialPostsCompilerService.SCHEMA)
        data = JsonService.parse_json(raw)
        posts = data.get("posts") if isinstance(data, dict) else None
        if not isinstance(posts, list) or not posts:
            raise ValueError("The model returned no social post drafts.")
        clean = []
        for post in posts[:total_drafts]:
            if not isinstance(post, dict):
                continue
            clean.append({
                "platform": str(post.get("platform") or platforms[min(len(clean), len(platforms)-1)]),
                "format": str(post.get("format") or post_type),
                "title": SocialPostsCompilerService._clean_visible_text(post.get("title")),
                "caption": SocialPostsCompilerService._clean_visible_text(post.get("caption")),
                "hashtags": [SocialPostsCompilerService._clean_visible_text(x) for x in (post.get("hashtags") or []) if str(x).strip()],
                "slides": [{"heading": SocialPostsCompilerService._clean_visible_text(x.get("heading", "")), "body": SocialPostsCompilerService._clean_visible_text(x.get("body", ""))} for x in (post.get("slides") or []) if isinstance(x, dict)],
                "thread_posts": [SocialPostsCompilerService._clean_visible_text(x) for x in (post.get("thread_posts") or []) if str(x).strip()],
                "source_refs": [str(x) for x in (post.get("source_refs") or [])],
            })
        if not clean:
            raise ValueError("The model returned social drafts in an unreadable format.")
        return clean
