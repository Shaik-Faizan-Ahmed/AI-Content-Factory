import html
import json
import re
import textwrap
from typing import Optional
from urllib.parse import quote, urlparse
from services.ai_service import AIService
from services.brand_profile_service import BrandProfileService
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

    # Stable metadata envelope with flexible ordered blocks. Optional fields
    # can be empty, so a news brief is not forced to look like a how-to guide.
    OUTPUT_SCHEMA = {
        "type": "object",
        "properties": {
            "article_type": {"type": "string", "enum": [
                "news", "explainer", "how_to", "opinion", "listicle",
                "comparison", "review", "profile", "case_study",
                "interview", "announcement", "evergreen_guide", "other",
            ]},
            "title": {"type": "string"},
            "meta_description": {"type": "string"},
            "target_reader": {"type": "string"},
            "angle": {"type": "string"},
            "as_of": {"type": "string"},
            "introduction": {"type": "string"},
            "sections": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "heading": {"type": "string"},
                        "blocks": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "kind": {"type": "string"},
                                    "text": {"type": "string"},
                                    "items": {"type": "array", "items": {"type": "string"}},
                                    "attribution": {"type": "string"},
                                    "source_refs": {"type": "array", "items": {"type": "string"}},
                                },
                                "required": ["kind", "text", "items", "attribution", "source_refs"],
                                "additionalProperties": False,
                            },
                        },
                    },
                    "required": ["heading", "blocks"],
                    "additionalProperties": False,
                },
            },
            "key_takeaways": {"type": "array", "items": {"type": "string"}},
            "conclusion": {"type": "string"},
            "faqs": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string"},
                        "answer": {"type": "string"},
                    },
                    "required": ["question", "answer"],
                    "additionalProperties": False,
                },
            },
            "pros_cons": {
                "type": "object",
                "properties": {
                    "pros": {"type": "array", "items": {"type": "string"}},
                    "cons": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["pros", "cons"],
                "additionalProperties": False,
            },
            "cta_text": {"type": "string"},
            "cta_url": {"type": "string"},
            "closing_question": {"type": "string"},
            "tags": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "article_type", "title", "meta_description", "target_reader", "angle", "as_of",
            "introduction", "sections", "key_takeaways", "conclusion", "faqs",
            "pros_cons", "cta_text", "cta_url", "closing_question", "tags",
        ],
        "additionalProperties": False,
    }

    @staticmethod
    def _plain_text(value) -> str:
        """Turn a model field into one safe, consistently spaced text block."""
        if not isinstance(value, str):
            return ""
        value = value.replace("\r", "\n")
        lines = [re.sub(r"\s+", " ", line).strip() for line in value.split("\n")]
        return " ".join(line for line in lines if line).strip()

    @staticmethod
    def _markdown_text(value) -> str:
        """Escape generated raw HTML while retaining visible prose in Markdown."""
        text = BlogCompilerService._plain_text(value)
        # Text fields are plain prose, never a place for the model to inject
        # Markdown structure or arbitrary destination URLs. Structure and
        # links are emitted only by this renderer from validated fields.
        text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
        text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
        text = re.sub(r"^#{1,6}\s+|^[-*+]\s+|^\d+[.)]\s+|^>\s+", "", text)
        return html.escape(text, quote=False)

    @staticmethod
    def _valid_source_catalog(sources: list) -> dict:
        """Assign prompt-local IDs to traceable HTTP(S) sources."""
        catalog = {}
        for source in sources or []:
            if not isinstance(source, dict):
                continue
            url = str(source.get("url") or "").strip()
            if not BlogCompilerService._is_http_url(url):
                continue
            source_id = f"S{len(catalog) + 1}"
            catalog[source_id] = {
                "title": BlogCompilerService._plain_text(source.get("title") or url),
                "url": quote(url, safe=":/?&=%#-._~"),
                "snippet": BlogCompilerService._plain_text(source.get("snippet") or "")[:500],
            }
        return catalog

    @staticmethod
    def _is_http_url(url: str) -> bool:
        try:
            parsed = urlparse(url)
            return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
        except ValueError:
            return False

    @staticmethod
    def _markdown_link(label: str, url: str) -> str:
        """Escape Markdown delimiters in link labels and encode unsafe URL chars."""
        safe_label = BlogCompilerService._markdown_text(label).replace("[", "(").replace("]", ")")
        safe_url = quote(url, safe=":/?&=%#-._~")
        return f"[{safe_label}]({safe_url})"

    @staticmethod
    def _assemble_markdown(article: dict, source_catalog: Optional[dict] = None, allowed_cta_urls: Optional[set] = None) -> str:
        """Render article blocks to Markdown; unknown block kinds degrade to text."""
        source_catalog = source_catalog or {}
        allowed_cta_urls = allowed_cta_urls or set()
        parts = []
        article_type = BlogCompilerService._plain_text(article.get("article_type")).lower()
        as_of = BlogCompilerService._markdown_text(article.get("as_of"))
        if article_type == "news" and as_of:
            parts.append(f"*Information as of {as_of}.*")
        intro = BlogCompilerService._markdown_text(article.get("introduction"))
        if intro:
            parts.append(intro)

        for section in article.get("sections", []):
            if not isinstance(section, dict):
                continue
            heading = BlogCompilerService._markdown_text(section.get("heading"))
            # Strip model-supplied heading markers; this compiler owns heading levels.
            heading = re.sub(r"^#+\s*", "", heading)
            blocks = section.get("blocks", [])
            if not isinstance(blocks, list):
                blocks = []
            rendered_blocks = []
            for block in blocks:
                if not isinstance(block, dict):
                    continue
                kind = BlogCompilerService._plain_text(block.get("kind")).lower()
                text = BlogCompilerService._markdown_text(block.get("text"))
                items = block.get("items", [])
                if not isinstance(items, list):
                    items = []
                items = [BlogCompilerService._markdown_text(item) for item in items]
                items = [item for item in items if item]
                if kind in {"bullets", "bullet_list"} and items:
                    rendered = "\n".join(f"- {item}" for item in items)
                elif kind in {"steps", "numbered_list", "ordered_list"} and items:
                    rendered = "\n".join(f"{index}. {item}" for index, item in enumerate(items, 1))
                elif kind in {"quote", "blockquote"} and text:
                    rendered = "> " + text
                    attribution = BlogCompilerService._markdown_text(block.get("attribution"))
                    if attribution:
                        rendered += "\n> — " + attribution
                elif kind == "comparison" and items:
                    rendered = "\n".join(f"- {item}" for item in items)
                    if text:
                        rendered = text + "\n\n" + rendered
                elif kind == "callout":
                    rendered = "\n".join([value for value in [text, *items] if value])
                    if rendered:
                        rendered = "> " + rendered.replace("\n", "\n> ")
                else:
                    # Paragraphs are canonical. Unknown kinds retain their text/items.
                    rendered = "\n\n".join([value for value in [text, *items] if value])
                source_links = []
                refs = block.get("source_refs", [])
                if isinstance(refs, list):
                    for ref in refs:
                        source = source_catalog.get(str(ref))
                        if source:
                            source_links.append(BlogCompilerService._markdown_link(source["title"], source["url"]))
                if rendered:
                    if source_links:
                        rendered += "\n\nSources: " + "; ".join(dict.fromkeys(source_links))
                    rendered_blocks.append(rendered)
            if heading and rendered_blocks:
                parts.append("## " + heading + "\n\n" + "\n\n".join(rendered_blocks))

        conclusion = BlogCompilerService._markdown_text(article.get("conclusion"))
        if conclusion:
            parts.append("## Conclusion\n\n" + conclusion)

        cta_text = BlogCompilerService._markdown_text(article.get("cta_text"))
        cta_url = BlogCompilerService._plain_text(article.get("cta_url"))
        if cta_text:
            if BlogCompilerService._is_http_url(cta_url) and cta_url in allowed_cta_urls:
                cta_text = BlogCompilerService._markdown_link(cta_text, cta_url)
            parts.append("## What to Do Next\n\n" + cta_text)
        closing_question = BlogCompilerService._markdown_text(article.get("closing_question"))
        if closing_question:
            parts.append(closing_question)

        return BlogCompilerService.normalize_markdown_body("\n\n".join(parts))

    @staticmethod
    def normalize_markdown_body(body: str) -> str:
        """Remove accidental paragraph indentation that Markdown treats as code."""
        body = (body or "").replace("\r\n", "\n").replace("\r", "\n").strip()
        if not body:
            return ""
        paragraphs = re.split(r"\n[ \t]*\n+", body)
        return "\n\n".join(
            textwrap.dedent(paragraph).strip()
            for paragraph in paragraphs
            if paragraph.strip()
        )

    @staticmethod
    def recover_markdown_body(blog: dict) -> str:
        """Recover a body spilled into malformed-JSON keys, then normalize it."""
        body = blog.get("body") if isinstance(blog, dict) else ""
        if not body and isinstance(blog, dict) and isinstance(blog.get("sections"), list):
            body = BlogCompilerService._assemble_markdown(
                blog,
                source_catalog=blog.get("citation_catalog") if isinstance(blog.get("citation_catalog"), dict) else {},
            )
        if not body and isinstance(blog, dict):
            known_keys = {"title", "meta_description", "body", "tags"}
            fragments = []
            for key, value in blog.items():
                if key in known_keys:
                    continue
                if isinstance(key, str) and len(key.strip()) > 20:
                    fragments.append(key.strip())
                if isinstance(value, str) and len(value.strip()) > 20:
                    fragments.append(value.strip())
            body = "\n\n".join(fragments)
        return BlogCompilerService.normalize_markdown_body(str(body or ""))

    @staticmethod
    def build(topic: str, cig: dict, research: str, ai_model: str, language: str,
              sources: Optional[list] = None, settings: Optional[dict] = None,
              brand_profile: Optional[dict] = None) -> dict:
        settings = settings or {}
        brand_blog = BrandProfileService.section(brand_profile, "blog")
        profile_keywords = BrandProfileService._lines(brand_blog.get("focus_keywords"))
        profile_keywords.extend(BrandProfileService._lines(BrandProfileService.section(brand_profile, "common").get("keywords")))
        article_type = str(settings.get("article_type", "auto") or "auto").strip().lower()
        if article_type == "auto" and brand_blog.get("article_type"):
            article_type = str(brand_blog["article_type"]).strip().lower()
        title_hint = str(settings.get("suggested_title", "") or "").strip()[:160]
        audience = str(settings.get("audience", "") or "").strip()[:500]
        tone = str(settings.get("tone", "auto") or "auto").strip().lower()
        if tone not in {"auto", "conversational", "professional", "educational", "persuasive", "analytical"}:
            tone = "auto"
        length = str(settings.get("length", "standard") or "standard").strip().lower()
        custom_instructions = str(settings.get("custom_instructions", "") or "").strip()[:3000]
        brand_guidance = BrandProfileService.prompt_context(brand_profile, "blog")
        requested_layout = {
            "table_of_contents": bool(settings.get("table_of_contents", True)),
            "key_takeaways": bool(settings.get("key_takeaways", True)),
            "faqs": bool(settings.get("faqs", False)),
            "pros_cons": bool(settings.get("pros_cons", False)),
            "callouts": bool(settings.get("callouts", False)),
        }
        valid_types = {"news", "explainer", "how_to", "opinion", "listicle", "comparison", "review", "profile", "case_study", "interview", "announcement", "evergreen_guide", "other"}
        if article_type not in valid_types:
            article_type = "auto"
        if length not in {"short", "standard", "in_depth"}:
            length = "standard"
        word_targets = {
            "short": {"news": "300-500", "other": "400-600", "default": "400-700"},
            "standard": {"news": "500-800", "other": "700-1000", "default": "800-1200"},
            "in_depth": {"news": "800-1200", "other": "1200-1700", "default": "1400-2000"},
        }
        word_range = word_targets[length].get(article_type, word_targets[length]["default"])
        length_instruction = f"Aim for {word_range} words in the article body."
        if article_type == "auto":
            length_instruction = (
                f"Use the {length} depth appropriate to the inferred article type: news {word_targets[length]['news']} words; "
                f"other types {word_targets[length]['default']} words."
            )
        ai = AIService(ai_model)
        source_catalog = BlogCompilerService._valid_source_catalog(sources or [])
        source_context = "\n".join(
            f"{source_id}: {source['title']} — {source['url']}\n   Evidence: {source['snippet']}"
            for source_id, source in source_catalog.items()
        ) or "No traceable source URLs were supplied. Do not invent citations or links."

        if cig and cig.get("key_points"):
            key_points_text = "\n".join([
                f"- {kp.get('point', '')} [importance: {kp.get('importance', 'medium')}]"
                for kp in cig.get("key_points", [])
            ])
            structure_text = "\n".join([
                f"{i+1}. {beat.get('beat', '')}: {beat.get('description', '')}"
                for i, beat in enumerate(cig.get("structure", []))
            ])
            content_context = f"""CONTENT INTENT GRAPH (use for audience, angle, and narrative cues):

Topic: {cig.get('topic', topic)}
Summary: {cig.get('summary', '')}
Hook: {cig.get('hook', '')}
Audience: {cig.get('audience', '')}
Tone: {cig.get('tone', '')}

Key Points (supporting facts; do not add unsupported details):
{key_points_text}

Shared narrative cues (adapt these to the requested blog article type; do not force a video/script outline onto the article):
{structure_text}

Keywords to work in naturally when appropriate: {", ".join(cig.get("keywords", []))}
Brand keywords to use only when relevant: {", ".join(dict.fromkeys(profile_keywords))}

Research report (factual context):
{(research or '')[:12000]}"""
        else:
            content_context = f"Research (factual context; do not invent details):\n{(research or '')[:12000]}"

        source_context = source_context[:10000]
        layout_instructions = "\n".join([
            f"- Table of contents: {'include navigable section headings in the article structure' if requested_layout['table_of_contents'] else 'do not add a table of contents'}.",
            f"- Key takeaways: {'return 3-5 concise supported points in key_takeaways' if requested_layout['key_takeaways'] else 'return an empty key_takeaways array'}.",
            f"- FAQs: {'return 3-5 useful, non-repetitive question/answer pairs' if requested_layout['faqs'] else 'return an empty faqs array'}.",
            f"- Pros/cons: {'return supported points in pros_cons only for review/comparison types' if requested_layout['pros_cons'] else 'return empty pros_cons arrays'}.",
            f"- Callouts: {'use callout blocks sparingly for genuinely useful tips or warnings, labeling them Tip or Warning' if requested_layout['callouts'] else 'do not use callout blocks'}.",
        ])
        tone_instruction = "Use a suitable clear tone based on the article type." if tone == "auto" else f"Write in a {tone} tone."
        audience_instruction = audience or (cig.get("audience", "") if isinstance(cig, dict) else "") or "general readers"
        title_instruction = f"Use this as a headline suggestion; refine its wording if useful while preserving its central promise: {title_hint}" if title_hint else "Create a suitable title from the topic."
        type_instruction = f"The user selected article type '{article_type}'; follow that type." if article_type != "auto" else "Infer the most suitable article type from the request."
        custom_instruction = f"Additional user instructions (follow when safe and consistent with facts):\n{custom_instructions}" if custom_instructions else ""
        length_retry = bool(settings.get("_length_retry"))
        layout_retry = bool(settings.get("_layout_retry"))
        previous_draft = settings.get("_previous_draft")
        length_retry_instruction = ""
        if isinstance(previous_draft, dict):
            length_retry_instruction = (
                "\nThe previous draft was substantially shorter than requested. Revise and expand it to meet the target "
                "using useful explanation, context, or supported examples; do not add filler or unsupported facts. "
                "Previous structured draft:\n" + json.dumps(previous_draft, ensure_ascii=False)[:18000]
            )
            missing_modules = settings.get("_missing_modules", [])
            if missing_modules:
                length_retry_instruction += " Also provide these enabled layout elements, which were missing: " + ", ".join(missing_modules) + "."

        prompt = f"""You are a careful blog writer. The request may ask for news, an explainer,
how-to, opinion, listicle, comparison, review, profile, case study, interview,
announcement, evergreen guide, or another type. Infer the most suitable type
and write that type; do not force every post into a how-to or the same outline.

Language: {language}
Topic: {topic}
Article type: {type_instruction}
Suggested title: {title_instruction}
Audience: Write for {audience_instruction}.
Tone: {tone_instruction}
Length: {length_instruction} Match depth to the article type; do not pad.
{custom_instruction}
{brand_guidance}
{length_retry_instruction}

{content_context}

Traceable source catalog (cite only these IDs; do not invent URLs):
{source_context}

Write a useful post that follows the request. Return structured fields; do not
write Markdown or HTML inside the content fields.

Rules:
- Use an accurate, clear, compelling title; include a target keyword naturally when it fits.
- Hook the intended reader, set relevant context, and state the value of the article. Do not invent statistics or anecdotes.
- Choose sections and ordered block kinds that suit the request. Use paragraphs, bullets, numbered steps, quotes, callouts, and comparisons only when they help.
- Keep paragraphs readable (usually 2-4 sentences), while honoring an explicit requested length or format.
- Conclusion, takeaways, FAQs, CTA, closing question, and as-of date are optional. Leave irrelevant fields empty; never add generic filler to satisfy a template.
{layout_instructions}
- For news/current events, set as_of only when the date is supplied in context, use source-backed facts, and cite relevant source IDs. Do not present old information as current.
- For opinions, distinguish viewpoint from established fact. For reviews/comparisons, use supplied criteria/evidence. For how-to posts, give actionable steps when requested.
- Cite supplied sources with IDs in the relevant block's source_refs. With no supplied sources, use no citations or invented links.
- Do not include a title heading in the article body; the app displays it separately.
- Do not invent facts, quotes, statistics, sources, or claims. State uncertainty plainly.
- Written in {language}.
- Honor an explicit length in the request. Otherwise choose a sensible length; do not pad a brief or news update into a long essay.

Return ONLY valid JSON with exactly these fields. Use empty strings/arrays for inapplicable optional fields.

{{
    "article_type": "one allowed type from the schema",
    "title": "compelling blog title, max 70 characters",
    "meta_description": "SEO meta description, 120-160 characters",
    "target_reader": "...",
    "angle": "...",
    "as_of": "... or empty",
    "introduction": "...",
    "sections": [{{"heading": "...", "blocks": [{{"kind": "paragraph|bullets|steps|quote|callout|comparison", "text": "...", "items": [], "attribution": "", "source_refs": []}}]}}],
    "key_takeaways": [],
    "conclusion": "... or empty",
    "faqs": [],
    "pros_cons": {{"pros": [], "cons": []}},
    "cta_text": "... or empty",
    "cta_url": "... or empty; only a URL supplied in the request or approved in brand settings",
    "closing_question": "... or empty",
    "tags": ["tag1", "tag2"]
}}

Return ONLY valid JSON. No markdown fences, no preamble.
"""

        def parse_response(response: str) -> dict:
            parsed = JsonService.parse_json(response)
            if isinstance(parsed, list):
                if len(parsed) == 1 and isinstance(parsed[0], dict):
                    parsed = parsed[0]
                elif parsed and all(isinstance(item, dict) for item in parsed):
                    merged = {}
                    for item in parsed:
                        merged.update(item)
                    parsed = merged
                elif parsed and isinstance(parsed[0], str):
                    parsed = JsonService.parse_json(" ".join(parsed))
            if not isinstance(parsed, dict):
                raise ValueError(f"Blog compiler returned non-dict: {type(parsed)}")
            return parsed

        try:
            blog = parse_response(ai.generate_structured(prompt, BlogCompilerService.OUTPUT_SCHEMA))
        except Exception as e:
            print(f"[BlogCompilerService] Structured generation failed ({e}); retrying with plain generation.")
            blog = parse_response(ai.generate(prompt))

        if not isinstance(blog.get("sections"), list):
            print("[BlogCompilerService] Structured response omitted sections; retrying once with plain generation.")
            blog = parse_response(ai.generate(prompt))
        if not isinstance(blog.get("sections"), list):
            raise ValueError("Blog compiler returned no valid article sections; regenerate the Blog content stage.")
        # Normalize malformed fields. Optional article modules remain optional.
        blog["sections"] = [
            {
                "heading": section.get("heading", ""),
                "blocks": section.get("blocks", []) if isinstance(section.get("blocks"), list) else [],
            }
            for section in blog["sections"]
            if isinstance(section, dict)
        ]
        for section in blog["sections"]:
            section["blocks"] = [
                {
                    "kind": block.get("kind", "paragraph"),
                    "text": block.get("text", ""),
                    "items": block.get("items", []) if isinstance(block.get("items"), list) else [],
                    "attribution": block.get("attribution", ""),
                    "source_refs": [str(ref) for ref in block.get("source_refs", []) if isinstance(ref, (str, int))]
                    if isinstance(block.get("source_refs"), list) else [],
                }
                for block in section["blocks"]
                if isinstance(block, dict)
            ]
        if not isinstance(blog.get("tags"), list):
            blog["tags"] = []
        if not isinstance(blog.get("key_takeaways"), list):
            blog["key_takeaways"] = []
        if not isinstance(blog.get("faqs"), list):
            blog["faqs"] = []
        blog["faqs"] = [
            {
                "question": BlogCompilerService._plain_text(item.get("question")),
                "answer": BlogCompilerService._plain_text(item.get("answer")),
            }
            for item in blog["faqs"]
            if isinstance(item, dict)
            and BlogCompilerService._plain_text(item.get("question"))
            and BlogCompilerService._plain_text(item.get("answer"))
        ]
        if not isinstance(blog.get("pros_cons"), dict):
            blog["pros_cons"] = {"pros": [], "cons": []}
        for field in ("pros", "cons"):
            values = blog["pros_cons"].get(field, [])
            blog["pros_cons"][field] = [BlogCompilerService._plain_text(v) for v in values if isinstance(v, str)] if isinstance(values, list) else []

        blog["article_type"] = article_type if article_type != "auto" else str(blog.get("article_type") or "other").strip().lower()
        allowed_types = {
            "news", "explainer", "how_to", "opinion", "listicle", "comparison",
            "review", "profile", "case_study", "interview", "announcement",
            "evergreen_guide", "other",
        }
        if blog["article_type"] not in allowed_types:
            blog["article_type"] = "other"
        blog["title"] = BlogCompilerService._plain_text(str(blog.get("title") or title_hint or topic))
        blog["suggested_title"] = title_hint
        blog["meta_description"] = BlogCompilerService._plain_text(str(blog.get("meta_description") or ""))
        blog["tags"] = [str(tag).strip() for tag in blog["tags"] if str(tag).strip()]
        for field in ("target_reader", "angle", "as_of", "introduction", "conclusion", "cta_text", "cta_url", "closing_question"):
            blog[field] = BlogCompilerService._plain_text(blog.get(field))
        blog["key_takeaways"] = [BlogCompilerService._plain_text(item) for item in blog["key_takeaways"]]
        blog["key_takeaways"] = [item for item in blog["key_takeaways"] if item]
        if not requested_layout["key_takeaways"]:
            blog["key_takeaways"] = []
        if not requested_layout["faqs"]:
            blog["faqs"] = []
        if not requested_layout["pros_cons"] or blog["article_type"] not in {"review", "comparison"}:
            blog["pros_cons"] = {"pros": [], "cons": []}
        if not requested_layout["callouts"]:
            for section in blog["sections"]:
                section["blocks"] = [block for block in section["blocks"] if str(block.get("kind", "")).lower() != "callout"]
        # A CTA becomes clickable only for a URL explicitly supplied in the
        # request or approved in the saved brand profile. Model-made URLs are never trusted.
        request_urls = {
            url.rstrip(".,;:!?)]}")
            for url in re.findall(r"https?://[^\s<>]+", topic or "")
        }
        approved_cta_url = str(BrandProfileService.section(brand_profile, "common").get("default_cta_url") or "").strip()
        if BlogCompilerService._is_http_url(approved_cta_url):
            request_urls.add(approved_cta_url.rstrip(".,;:!?)]}"))
        blog["body"] = BlogCompilerService._assemble_markdown(blog, source_catalog, request_urls)
        blog["layout"] = requested_layout
        blog["citation_catalog"] = source_catalog
        blog["sources_used"] = [
            source_catalog[source_id]
            for section in blog["sections"]
            for block in section["blocks"]
            for source_id in block["source_refs"]
            if source_id in source_catalog
        ]
        blog["sources_used"] = list({item["url"]: item for item in blog["sources_used"]}.values())
        word_count = len(re.findall(r"\b[\w'-]+\b", blog["body"]))
        section_count = sum(
            1 for section in blog["sections"]
            if isinstance(section, dict)
            and BlogCompilerService._plain_text(section.get("heading"))
            and any(
                BlogCompilerService._plain_text(block.get("text"))
                or any(BlogCompilerService._plain_text(item) for item in block.get("items", []))
                for block in section["blocks"]
            )
        )
        if not blog["title"] or not blog["meta_description"]:
            raise ValueError("Blog compiler omitted the title or meta description; regenerate the Blog content stage.")
        if not blog["introduction"] or section_count < 1 or word_count < 35:
            raise ValueError(
                f"Blog compiler returned an incomplete article ({word_count} words or missing core content). "
                "The content stage must be regenerated before publishing."
            )

        effective_word_range = word_targets[length].get(blog["article_type"], word_targets[length]["default"])
        minimum_words = int(effective_word_range.split("-")[0])
        missing_modules = []
        if requested_layout["key_takeaways"] and not blog["key_takeaways"]:
            missing_modules.append("key takeaways")
        if requested_layout["faqs"] and not blog["faqs"]:
            missing_modules.append("FAQ question-and-answer pairs")
        if requested_layout["pros_cons"] and blog["article_type"] in {"review", "comparison"}:
            if not blog["pros_cons"]["pros"] or not blog["pros_cons"]["cons"]:
                missing_modules.append("supported pros and cons")
        if (word_count < minimum_words or missing_modules) and not length_retry and not layout_retry:
            retry_settings = dict(settings)
            retry_settings["_length_retry"] = True
            retry_settings["_layout_retry"] = True
            retry_settings["_missing_modules"] = missing_modules
            retry_settings["_previous_draft"] = blog
            return BlogCompilerService.build(
                topic=topic, cig=cig, research=research, ai_model=ai_model,
                language=language, sources=sources, settings=retry_settings,
                brand_profile=brand_profile,
            )
        if missing_modules:
            raise ValueError(
                "The blog generator could not produce the enabled layout elements: "
                + ", ".join(missing_modules) + ". Regenerate the Blog content stage."
            )
        blog["requested_length"] = length
        blog["target_word_range"] = effective_word_range
        blog["word_count"] = word_count
        blog["length_warning"] = (
            f"Generated article has {word_count} words; requested range is {effective_word_range}."
            if word_count < minimum_words else ""
        )

        return blog
