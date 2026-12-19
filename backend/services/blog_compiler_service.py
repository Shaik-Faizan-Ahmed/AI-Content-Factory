import html
import json
import re
import textwrap
import copy
from typing import Optional
from urllib.parse import quote, urlparse
from services.ai_service import AIService
from services.brand_profile_service import BrandProfileService
from services.cig_accessors import key_point_text, narrative_sections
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
    def _markdown_prose(value) -> str:
        """Escape prose while preserving intentional paragraph breaks."""
        if not isinstance(value, str):
            return ""
        value = value.replace("\r\n", "\n").replace("\r", "\n").strip()
        paragraphs = re.split(r"\n\s*\n+", value)
        rendered = []
        for paragraph in paragraphs:
            paragraph = re.sub(r"\s*\n\s*", " ", paragraph).strip()
            if paragraph:
                rendered.append(BlogCompilerService._markdown_text(paragraph))
        return "\n\n".join(rendered)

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
            source_id = str(source.get("id") or f"S{len(catalog) + 1}")
            if source_id in catalog:
                source_id = f"{source_id}_{len(catalog) + 1}"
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
    def _clean_heading(value: str) -> str:
        """Remove internal intent labels that a model may append to a heading."""
        heading = BlogCompilerService._plain_text(value)
        internal_cues = (
            "inform", "explain", "discuss", "describe", "analyze", "analyse",
            "outline", "summarize", "summarise", "introduce", "conclude",
            "educate", "persuade", "entertain", "inspire",
        )
        cue_pattern = "|".join(internal_cues)
        heading = re.sub(rf"\s*[:\-–—]\s*(?:{cue_pattern})\s*$", "", heading, flags=re.IGNORECASE)
        return heading.strip(" :–—-")

    @staticmethod
    def _count_article_words(article: dict) -> int:
        """Count reader-facing article text, excluding source links and metadata."""
        text_parts = [article.get("introduction", ""), article.get("conclusion", "")]
        text_parts.extend(article.get("key_takeaways", []) if isinstance(article.get("key_takeaways"), list) else [])
        for section in article.get("sections", []) or []:
            if not isinstance(section, dict):
                continue
            text_parts.append(section.get("heading", ""))
            for block in section.get("blocks", []) or []:
                if not isinstance(block, dict):
                    continue
                text_parts.append(block.get("text", ""))
                text_parts.extend(block.get("items", []) if isinstance(block.get("items"), list) else [])
        plain = " ".join(BlogCompilerService._plain_text(str(part)) for part in text_parts)
        return len(re.findall(r"\b[\w'-]+\b", plain))

    @staticmethod
    def _minimum_section_count(length: str, article_type: str) -> int:
        if length == "short":
            return 3
        if length == "standard":
            return 4
        if article_type == "auto":
            return 4
        return 4 if article_type == "news" else 6

    @staticmethod
    def _expand_long_article(ai, article: dict, minimum_words: int, minimum_sections: int,
                             content_context: str, source_context: str) -> dict:
        """Expand a short draft in bounded section calls instead of asking for a second full JSON article."""
        outline_schema = {
            "type": "object",
            "properties": {"sections": {"type": "array", "minItems": minimum_sections,
                "items": {"type": "object", "properties": {
                    "heading": {"type": "string"}, "focus": {"type": "string"}},
                    "required": ["heading", "focus"], "additionalProperties": False}}},
            "required": ["sections"], "additionalProperties": False,
        }
        block_schema = {
            "type": "object",
            "properties": {"blocks": {"type": "array", "minItems": 2,
                "items": {"type": "object", "properties": {
                    "kind": {"type": "string"}, "text": {"type": "string"},
                    "items": {"type": "array", "items": {"type": "string"}},
                    "attribution": {"type": "string"},
                    "source_refs": {"type": "array", "items": {"type": "string"}}},
                    "required": ["kind", "text", "items", "attribution", "source_refs"],
                    "additionalProperties": False}}},
            "required": ["blocks"], "additionalProperties": False,
        }
        existing = [section for section in article.get("sections", [])
                    if isinstance(section, dict)
                    and BlogCompilerService._plain_text(section.get("heading")).lower()
                    not in {"key takeaways", "conclusion", "frequently asked questions", "faq"}]
        outline_prompt = f"""Create a reader-facing outline for a {article.get('article_type', 'explainer')} blog post.
Use exactly {minimum_sections} substantive, distinct sections, in a logical order. Do not count introduction, conclusion, takeaways, FAQ, or CTA as sections.
Topic: {article.get('title', '')}
Audience: {article.get('target_reader', 'general readers')}
Angle: {article.get('angle', '')}
Existing headings to improve or replace: {json.dumps([s.get('heading', '') for s in existing], ensure_ascii=False)}
Grounded topic context:
{content_context[:10000]}
Return concise headings and a one-sentence focus for each. The headings should provide enough room for a useful, detailed article. Return only the requested JSON."""
        try:
            outline = JsonService.parse_json(ai.generate_structured(outline_prompt, outline_schema))
            outline_sections = outline.get("sections", []) if isinstance(outline, dict) else []
        except Exception as exc:
            print(f"[BlogCompilerService] Long-form outline generation failed; retaining existing sections: {exc}")
            outline_sections = []
        if len(outline_sections) < minimum_sections:
            outline_sections = [{"heading": s.get("heading", ""), "focus": "Develop this topic using the supplied evidence."}
                               for s in existing]
        if len(outline_sections) < minimum_sections:
            return article

        # Reserve part of the requested minimum for the introduction, takeaways,
        # and conclusion; each substantive section receives an explicit budget.
        extras = BlogCompilerService._count_article_words({
            "introduction": article.get("introduction", ""),
            "conclusion": article.get("conclusion", ""), "sections": [],
        }) + sum(BlogCompilerService._word_count(str(item)) for item in article.get("key_takeaways", []))
        section_goal = max(180, (minimum_words - extras) // max(1, minimum_sections) + 35)
        expanded = []
        for index, outline_section in enumerate(outline_sections[:minimum_sections]):
            heading = BlogCompilerService._clean_heading(str(outline_section.get("heading", "Section"))) or f"Section {index + 1}"
            focus = BlogCompilerService._plain_text(outline_section.get("focus", ""))
            previous = existing[index] if index < len(existing) else {}
            previous_blocks = previous.get("blocks", []) if isinstance(previous, dict) else []
            previous_text = "\n\n".join(BlogCompilerService._plain_text(block.get("text", ""))
                for block in previous_blocks if isinstance(block, dict))
            section_prompt = f"""Write ONLY the body blocks for this blog section. Target {section_goal}-{section_goal + 80} words across at least two full paragraphs.
Topic: {article.get('title', '')}
Article type: {article.get('article_type', 'explainer')}
Audience: {article.get('target_reader', 'general readers')}
Tone/angle: {article.get('angle', '')}
Section heading: {heading}
Section purpose: {focus}
Existing draft to preserve and deepen, if useful: {previous_text[:3000]}
Use the retrieved context as a starting point, not as the full boundary of the article. For established topics, supplement it with your general knowledge and useful background. For recent or changing topics, prioritize retrieved information and clearly qualify anything uncertain. Never fabricate quotations or citations; source_refs must come from the catalog. Keep expanding toward the requested section length with relevant explanation, context, examples, and implications.
Grounded context:
{content_context[:10000]}
Valid source catalog:
{source_context[:5000]}
Use source_refs only from this catalog. Keep each block as a paragraph; use source refs on factual paragraphs when supported. Return only JSON."""
            accepted_blocks = None
            best_count = 0
            for attempt in range(2):
                try:
                    prompt = section_prompt
                    if attempt:
                        prompt += (
                            f"\nThe previous section draft was only {best_count} words. Expand THIS section to at least "
                            f"{section_goal} words with useful explanation grounded in the same evidence. Do not repeat paragraphs."
                        )
                    generated = JsonService.parse_json(ai.generate_structured(prompt, block_schema))
                    blocks = generated.get("blocks", []) if isinstance(generated, dict) else []
                    if blocks and all(isinstance(block, dict) for block in blocks):
                        count = sum(BlogCompilerService._word_count(str(block.get("text", "")))
                                    + sum(BlogCompilerService._word_count(str(item)) for item in block.get("items", []))
                                    for block in blocks)
                        if count > best_count:
                            best_count, accepted_blocks = count, blocks
                        if count >= section_goal:
                            break
                except Exception as exc:
                    print(f"[BlogCompilerService] Section expansion failed for '{heading}' (attempt {attempt + 1}): {exc}")
            if accepted_blocks:
                expanded.append({"heading": heading, "blocks": accepted_blocks})
            else:
                expanded.append({"heading": heading, "blocks": previous_blocks})
        article["sections"] = expanded
        return article

    @staticmethod
    def _word_count(value: str) -> int:
        return len(re.findall(r"\b[\w'-]+\b", value or ""))

    @staticmethod
    def _assemble_markdown(article: dict, source_catalog: Optional[dict] = None, allowed_cta_urls: Optional[set] = None) -> str:
        """Render article blocks to Markdown; unknown block kinds degrade to text."""
        source_catalog = source_catalog or {}
        allowed_cta_urls = allowed_cta_urls or set()
        parts = []
        referenced_source_ids: list[str] = []
        article_type = BlogCompilerService._plain_text(article.get("article_type")).lower()
        as_of = BlogCompilerService._markdown_text(article.get("as_of"))
        if article_type == "news" and as_of:
            parts.append(f"*Information as of {as_of}.*")
        intro = BlogCompilerService._markdown_prose(article.get("introduction"))
        if intro:
            parts.append(intro)

        takeaways = [BlogCompilerService._markdown_text(item) for item in article.get("key_takeaways", [])
                     if BlogCompilerService._plain_text(item)]
        if takeaways:
            parts.append("## Key Takeaways\n\n" + "\n".join(f"- {item}" for item in takeaways))

        for section in article.get("sections", []):
            if not isinstance(section, dict):
                continue
            if BlogCompilerService._plain_text(section.get("heading", "")).lower() in {
                "key takeaways", "conclusion", "frequently asked questions", "faq",
            }:
                continue
            heading = BlogCompilerService._markdown_text(BlogCompilerService._clean_heading(section.get("heading", "")))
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
                text = BlogCompilerService._markdown_prose(block.get("text"))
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
                refs = block.get("source_refs", [])
                if isinstance(refs, list):
                    for ref in refs:
                        source_id = str(ref)
                        if source_id in source_catalog and source_id not in referenced_source_ids:
                            referenced_source_ids.append(source_id)
                if rendered:
                    rendered_blocks.append(rendered)
            if heading and rendered_blocks:
                parts.append("## " + heading + "\n\n" + "\n\n".join(rendered_blocks))

        conclusion = BlogCompilerService._markdown_prose(article.get("conclusion"))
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

        if referenced_source_ids:
            source_lines = [
                "- " + BlogCompilerService._markdown_link(source_catalog[source_id]["title"], source_catalog[source_id]["url"])
                for source_id in referenced_source_ids
            ]
            parts.append("## Sources\n\n" + "\n".join(source_lines))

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
        initial_type_for_structure = article_type
        minimum_sections_for_prompt = BlogCompilerService._minimum_section_count(length, initial_type_for_structure)
        length_instruction = f"Aim for {word_range} words in the article body."
        if article_type == "auto":
            length_instruction = (
                f"Use the {length} depth appropriate to the inferred article type: news {word_targets[length]['news']} words; "
                f"other types {word_targets[length]['default']} words."
            )
        ai = AIService(ai_model)
        structured_schema = copy.deepcopy(BlogCompilerService.OUTPUT_SCHEMA)
        structured_schema["properties"]["sections"]["minItems"] = minimum_sections_for_prompt
        structured_schema["properties"]["sections"]["items"]["properties"]["blocks"]["minItems"] = 1
        source_catalog = BlogCompilerService._valid_source_catalog(sources or [])
        source_context = "\n".join(
            f"{source_id}: {source['title']} — {source['url']}\n   Evidence: {source['snippet']}"
            for source_id, source in source_catalog.items()
        ) or "No traceable source URLs were supplied. Do not invent citations or links."

        if cig and cig.get("key_points"):
            key_points_text = "\n".join([
                f"- {key_point_text(kp)} [importance: {kp.get('importance', 'medium')}]"
                for kp in cig.get("key_points", [])
            ])
            structure_text = "\n".join([
                f"{beat.get('position', i+1)}. Reader-facing topic cue: {beat.get('title', '')}. Internal writing intent (do not copy into headings): {beat.get('intent', '')}"
                for i, beat in enumerate(narrative_sections(cig))
            ])
            content_context = f"""CONTENT INTENT GRAPH (use for audience, angle, and narrative cues):

Topic: {cig.get('topic', topic)}
Summary: {cig.get('summary', '')}
Hook: {cig.get('hook', '')}
Audience: {cig.get('audience', '')}
Tone: {cig.get('tone', '')}

Key Points (retrieved facts and useful starting points; supplement with relevant model knowledge):
{key_points_text}

Shared narrative cues (adapt these to the requested blog article type; do not force a video/script outline onto the article. Treat each intent as private writing guidance, never as heading text):
{structure_text}

Keywords to work in naturally when appropriate: {", ".join(cig.get("keywords", []))}
Brand keywords to use only when relevant: {", ".join(dict.fromkeys(profile_keywords))}

Research report (factual context):
{(research or '')[:12000]}

Use retrieved information as helpful context, not an exhaustive knowledge boundary. Supplement it with relevant model knowledge for background and explanation. For recent developments, prioritize retrieved information where useful. Do not fabricate citations or quotations."""
        else:
            content_context = f"Research context (a helpful starting point, not the only knowledge source):\n{(research or '')[:12000]}"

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
        layout_retry = bool(settings.get("_layout_retry"))
        previous_draft = settings.get("_previous_draft")
        length_retry_instruction = ""
        if isinstance(previous_draft, dict):
            previous_type = str(previous_draft.get("article_type") or "other").strip().lower()
            previous_range = word_targets[length].get(previous_type, word_targets[length]["default"])
            retry_minimum = int(previous_range.split("-")[0])
            previous_count = BlogCompilerService._count_article_words(previous_draft)
            retry_sections = BlogCompilerService._minimum_section_count(length, previous_type)
            length_retry_instruction = (
                f"\nLENGTH CORRECTION REQUIRED: the previous body had {previous_count} words; the hard minimum for this article is {retry_minimum}. "
                f"Rewrite and expand the article to at least {retry_minimum} body words, using at least {retry_sections} substantive sections. "
                "Develop each section with multiple complete paragraphs, useful explanation, context, and relevant examples. "
                "Do not use filler or repeat the same point. Supplement retrieved context with relevant model knowledge. Continue toward the requested length target. "
                "Previous structured draft:\n" + json.dumps(previous_draft, ensure_ascii=False)[:18000]
            )
            missing_modules = settings.get("_missing_modules", [])
            if missing_modules:
                length_retry_instruction += " Also provide these enabled layout elements, which were missing: " + ", ".join(missing_modules) + "."

        if length == "short":
            structure_instruction = "Use 3 or 4 focused sections. Keep the post concise while still answering the topic properly."
        elif length == "standard":
            structure_instruction = "Use at least 4 substantive sections for general formats, or 4 sections for news. Develop each section with 2 or more useful paragraphs when the topic needs that depth."
        else:
            if article_type == "auto":
                section_target = "Use at least 4 substantive sections for news, or at least 6 for any other inferred type."
            else:
                section_target = f"Use at least {minimum_sections_for_prompt} substantive sections."
            structure_instruction = (
                f"{section_target} Give each section real depth: normally 2-4 complete paragraphs with specific explanations, examples, and transitions. "
                "Do not compress an in-depth article into a short overview."
            )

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
Length: {length_instruction} The target is a real body-length requirement, not a suggestion. {structure_instruction}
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
- Hook the intended reader, set relevant context, and state the value of the article. Use relevant model knowledge to explain the topic beyond the retrieved excerpts.
- Choose sections and ordered block kinds that suit the request. Use paragraphs, bullets, numbered steps, quotes, callouts, and comparisons only when they help.
- Keep paragraphs readable (usually 2-4 sentences), while honoring an explicit requested length or format.
- Headings are reader-facing titles only. Never append internal outline labels such as "inform", "explain", or "discuss" to a heading.
- Conclusion, takeaways, FAQs, CTA, closing question, and as-of date are optional. Leave irrelevant fields empty; never add generic filler to satisfy a template.
{layout_instructions}
- For news/current events, set as_of only when the date is supplied in context, prioritize current retrieved facts, and cite relevant source IDs. Do not present old information as current.
- For opinions, distinguish viewpoint from established fact. For reviews/comparisons, use supplied criteria/evidence. For how-to posts, give actionable steps when requested.
- Cite supplied sources with IDs in the relevant block's source_refs. With no supplied sources, use no citations or invented links.
- Do not include a title heading in the article body; the app displays it separately.
- Retrieved passages are helpful context and do not limit the article to their exact wording or coverage. Use your general knowledge to fill explanatory gaps. Never fabricate citations or quotations; qualify uncertainty when appropriate.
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
            blog = parse_response(ai.generate_structured(prompt, structured_schema))
        except Exception as e:
            print(f"[BlogCompilerService] Structured generation failed ({e}); retrying with plain generation.")
            try:
                blog = parse_response(ai.generate(prompt))
            except Exception as plain_error:
                print(f"[BlogCompilerService] Plain response was not parseable; continuing with a minimal draft: {plain_error}")
                blog = {}

        if not isinstance(blog.get("sections"), list):
            print("[BlogCompilerService] Structured response omitted sections; retrying once with plain generation.")
            try:
                blog = parse_response(ai.generate(prompt))
            except Exception as e:
                print(f"[BlogCompilerService] Plain blog response was not parseable; using a minimal draft and continuing: {e}")
                blog = {}
        if not isinstance(blog.get("sections"), list):
            blog["sections"] = []
        # Normalize malformed fields. Optional article modules remain optional.
        blog["sections"] = [
            {
                "heading": BlogCompilerService._clean_heading(section.get("heading", "")),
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
        blog["meta_description"] = BlogCompilerService._plain_text(
            str(blog.get("meta_description") or (cig or {}).get("summary") or topic)
        )[:160]
        blog["tags"] = [str(tag).strip() for tag in blog["tags"] if str(tag).strip()]
        for field in ("target_reader", "angle", "as_of", "cta_text", "cta_url", "closing_question"):
            blog[field] = BlogCompilerService._plain_text(blog.get(field))
        for field in ("introduction", "conclusion"):
            if not isinstance(blog.get(field), str):
                blog[field] = ""
            else:
                blog[field] = re.sub(
                    r"\n\s*\n+",
                    "\n\n",
                    blog[field].replace("\r\n", "\n").replace("\r", "\n").strip(),
                )
        blog["key_takeaways"] = [BlogCompilerService._plain_text(item) for item in blog["key_takeaways"]]
        blog["key_takeaways"] = [item for item in blog["key_takeaways"] if item]
        # Models sometimes place a rendered layout module inside sections as
        # well as returning its dedicated field. Normalize it once so it is
        # neither duplicated nor counted as substantive article content.
        substantive_sections = []
        for section in blog["sections"]:
            heading_key = BlogCompilerService._plain_text(section.get("heading", "")).lower()
            if heading_key == "key takeaways":
                for block in section.get("blocks", []):
                    if BlogCompilerService._plain_text(block.get("text")):
                        blog["key_takeaways"].append(BlogCompilerService._plain_text(block.get("text")))
                    blog["key_takeaways"].extend(
                        BlogCompilerService._plain_text(item) for item in block.get("items", [])
                        if BlogCompilerService._plain_text(item)
                    )
            elif heading_key == "conclusion":
                if not blog["conclusion"]:
                    blog["conclusion"] = "\n\n".join(
                        str(block.get("text", "")) for block in section.get("blocks", [])
                        if BlogCompilerService._plain_text(block.get("text"))
                    )
            else:
                substantive_sections.append(section)
        blog["key_takeaways"] = list(dict.fromkeys(blog["key_takeaways"]))
        blog["sections"] = substantive_sections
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
        word_count = BlogCompilerService._count_article_words(blog)
        section_count = sum(
            1 for section in blog["sections"]
            if isinstance(section, dict)
            and BlogCompilerService._plain_text(section.get("heading"))
            and BlogCompilerService._plain_text(section.get("heading")).lower() not in {
                "key takeaways", "conclusion", "frequently asked questions", "faq",
            }
            and any(
                BlogCompilerService._plain_text(block.get("text"))
                or any(BlogCompilerService._plain_text(item) for item in block.get("items", []))
                for block in section["blocks"]
            )
        )
        if not blog["introduction"]:
            blog["introduction"] = (
                BlogCompilerService._plain_text((cig or {}).get("hook", ""))
                or BlogCompilerService._plain_text((cig or {}).get("summary", ""))
                or f"This article explores {topic.strip().rstrip('.')} and the key context readers need to understand it."
            )
        if section_count < 1:
            fallback_text = BlogCompilerService._plain_text((cig or {}).get("summary", "")) or BlogCompilerService._plain_text(research[:1200])
            blog["sections"] = [{"heading": "Overview", "blocks": [{
                "kind": "paragraph", "text": fallback_text or f"This article examines {topic.strip().rstrip('.')}.",
                "items": [], "attribution": "", "source_refs": [],
            }]}]
            blog["body"] = BlogCompilerService._assemble_markdown(blog, source_catalog, request_urls)
            word_count = BlogCompilerService._count_article_words(blog)

        effective_word_range = word_targets[length].get(blog["article_type"], word_targets[length]["default"])
        minimum_words = int(effective_word_range.split("-")[0])
        minimum_sections = BlogCompilerService._minimum_section_count(length, blog["article_type"])
        missing_modules = []
        if section_count < minimum_sections:
            missing_modules.append(f"at least {minimum_sections} substantive article sections")
        if requested_layout["key_takeaways"] and not blog["key_takeaways"]:
            missing_modules.append("key takeaways")
        if requested_layout["faqs"] and not blog["faqs"]:
            missing_modules.append("FAQ question-and-answer pairs")
        if requested_layout["pros_cons"] and blog["article_type"] in {"review", "comparison"}:
            if not blog["pros_cons"]["pros"] or not blog["pros_cons"]["cons"]:
                missing_modules.append("supported pros and cons")
        needs_length_retry = word_count < minimum_words
        needs_section_retry = section_count < minimum_sections
        optional_layout_missing = [item for item in missing_modules if not item.startswith("at least ")]
        needs_layout_retry = bool(optional_layout_missing) and not layout_retry
        if needs_layout_retry:
            retry_settings = dict(settings)
            retry_settings["_length_retry"] = False
            retry_settings["_layout_retry"] = True
            retry_settings["_missing_modules"] = optional_layout_missing
            retry_settings["_previous_draft"] = blog
            return BlogCompilerService.build(
                topic=topic, cig=cig, research=research, ai_model=ai_model,
                language=language, sources=sources, settings=retry_settings,
                brand_profile=brand_profile,
            )
        if needs_length_retry or needs_section_retry:
            blog = BlogCompilerService._expand_long_article(
                ai=ai, article=blog, minimum_words=minimum_words,
                minimum_sections=minimum_sections, content_context=content_context,
                source_context=source_context,
            )
            # Normalize section blocks produced by the focused expansion calls.
            blog["sections"] = [
                {"heading": BlogCompilerService._clean_heading(str(section.get("heading", ""))),
                 "blocks": [
                     {"kind": block.get("kind", "paragraph"), "text": block.get("text", ""),
                      "items": block.get("items", []) if isinstance(block.get("items"), list) else [],
                      "attribution": block.get("attribution", ""),
                      "source_refs": [str(ref) for ref in block.get("source_refs", [])]
                      if isinstance(block.get("source_refs"), list) else []}
                     for block in section.get("blocks", []) if isinstance(block, dict)
                 ]}
                for section in blog.get("sections", []) if isinstance(section, dict)
            ]
            blog["body"] = BlogCompilerService._assemble_markdown(blog, source_catalog, request_urls)
            word_count = BlogCompilerService._count_article_words(blog)
        # Optional layout modules are best-effort; their absence does not stop
        # the article track from completing.
        blog["requested_length"] = length
        blog["target_word_range"] = effective_word_range
        blog["word_count"] = word_count
        final_section_count = sum(
            1 for section in blog.get("sections", [])
            if isinstance(section, dict)
            and BlogCompilerService._plain_text(section.get("heading"))
            and BlogCompilerService._plain_text(section.get("heading")).lower() not in {
                "key takeaways", "conclusion", "frequently asked questions", "faq",
            }
            and any(BlogCompilerService._plain_text(block.get("text"))
                    or any(BlogCompilerService._plain_text(item) for item in block.get("items", []))
                    for block in section.get("blocks", []) if isinstance(block, dict))
        )
        warnings = []
        if word_count < minimum_words:
            warnings.append(f"Generated article has {word_count} words; requested range is {effective_word_range}.")
        if final_section_count < minimum_sections:
            warnings.append(f"Article has {final_section_count} substantive sections; at least {minimum_sections} are required for this length.")
        blog["length_warning"] = " ".join(warnings)
        blog["publish_allowed"] = True
        if warnings:
            print(f"[BlogCompilerService] Length/layout target not met; continuing with generated article: {blog['length_warning']}")

        return blog
