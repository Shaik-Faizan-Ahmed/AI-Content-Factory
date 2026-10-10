from __future__ import annotations

import base64
import io
import re
from PIL import Image, ImageDraw, ImageFont


class BrandProfileService:
    """Prompt adapters and safe defaults for the optional account brand profile."""

    @staticmethod
    def section(profile: dict | None, key: str) -> dict:
        value = (profile or {}).get(key, {})
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _lines(value) -> list[str]:
        if isinstance(value, list):
            values = value
        else:
            values = re.split(r"[\n,;]+", str(value or ""))
        return [str(item).strip() for item in values if str(item).strip()]

    @classmethod
    def prompt_context(cls, profile: dict | None, fmt: str, *, include_opening: bool = True,
                       include_closing: bool = True) -> str:
        common = cls.section(profile, "common")
        specific = cls.section(profile, fmt)
        entries = []

        def add(label, value):
            if value is not None and str(value).strip():
                entries.append(f"- {label}: {str(value).strip()}")

        add("brand", common.get("brand_name"))
        add("what the brand does", common.get("description"))
        add("positioning and differentiators", common.get("positioning"))
        add("intended audience", common.get("audience"))
        add("brand voice", common.get("voice"))
        add("personality", common.get("personality"))
        add("storytelling preferences", common.get("storytelling"))
        add("editorial guardrails", common.get("guardrails"))
        preferred = cls._lines(common.get("preferred_terms"))
        avoided = cls._lines(common.get("avoided_terms"))
        if preferred:
            add("preferred terminology", ", ".join(preferred))
        if avoided:
            add("terms to avoid", ", ".join(avoided))
        add("default call to action", common.get("default_cta"))
        add("approved call-to-action link", common.get("default_cta_url"))

        if fmt == "video":
            add("visual direction", specific.get("visual_style") or common.get("visual_style"))
            add("brand colors for visuals", specific.get("brand_colors") or common.get("brand_colors"))
            add("video pacing and structure", specific.get("pacing"))
            add("recurring visual motifs", specific.get("visual_motifs"))
            if include_opening:
                add("opening direction (use this to shape the first spoken line; interpret naturally and never read this instruction verbatim)", specific.get("opening_instruction"))
            if include_closing:
                add("closing direction (use this to shape the final spoken line; interpret naturally and never read this instruction verbatim)", specific.get("closing_instruction"))
        elif fmt == "blog":
            add("editorial conventions", specific.get("editorial_rules"))
            add("default introduction approach", specific.get("opening_instruction"))
            add("default conclusion approach", specific.get("closing_instruction"))
            add("approved internal links", specific.get("internal_links"))
        elif fmt == "podcast":
            add("show name", specific.get("show_name"))
            add("host roles and dynamic", specific.get("host_roles"))
            add("show-notes format", specific.get("show_notes_style"))
            if include_opening:
                add("opening direction (use for the first spoken turn; write natural spoken words and do not repeat the instruction)", specific.get("opening_instruction"))
            if include_closing:
                add("closing direction (use for the final spoken turn; write natural spoken words and do not repeat the instruction)", specific.get("closing_instruction"))
        elif fmt == "social":
            add("visual direction", specific.get("visual_style") or common.get("visual_style"))
            add("hook direction (create an original hook; do not repeat this instruction)", specific.get("hook_instruction"))
            add("ending direction", specific.get("ending_instruction"))
            add("signature phrases (use selectively, do not force)", ", ".join(cls._lines(specific.get("signature_phrases"))))
            add("emoji preference", specific.get("emoji_policy"))

        if fmt in {"video", "podcast", "social"} and cls._lines(common.get("hashtags")):
            add("brand hashtags (use where the output supports hashtags)", " ".join(cls._lines(common.get("hashtags"))))
        if fmt in {"video", "blog", "podcast", "social"} and cls._lines(common.get("keywords")):
            add("brand keywords (include naturally where relevant)", ", ".join(cls._lines(common.get("keywords"))))
        if not entries:
            return ""
        if fmt == "video":
            heading = "VIDEO BRAND DIRECTIONS (user-approved directions; preserve the intended brand identity and apply the saved guidance where it fits):"
        else:
            heading = "BRAND PROFILE GUIDANCE (apply only where relevant; factual accuracy and project instructions take priority):"
        return heading + "\n" + "\n".join(entries)

    @classmethod
    def apply_image_mark(cls, image_path: str, profile: dict | None):
        common = cls.section(profile, "common")
        logo_data = str(common.get("logo_data_url") or "")
        watermark = bool(common.get("watermark_brand_name"))
        brand_name = str(common.get("brand_name") or "").strip()
        if not logo_data and not (watermark and brand_name):
            return
        try:
            if logo_data.startswith("data:image/") and "," in logo_data:
                logo = Image.open(io.BytesIO(base64.b64decode(logo_data.split(",", 1)[1]))).convert("RGBA")
            else:
                logo = None
            with Image.open(image_path) as original:
                canvas = original.convert("RGBA")
            pad = max(18, int(canvas.width * 0.025))
            if logo is not None:
                max_w, max_h = int(canvas.width * 0.18), int(canvas.height * 0.18)
                logo.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
                canvas.alpha_composite(logo, (canvas.width - logo.width - pad, canvas.height - logo.height - pad))
            else:
                draw = ImageDraw.Draw(canvas)
                font_size = max(18, int(canvas.width * 0.026))
                try:
                    font = ImageFont.truetype("arial.ttf", font_size)
                except OSError:
                    font = ImageFont.load_default()
                bbox = draw.textbbox((0, 0), brand_name, font=font)
                x = canvas.width - (bbox[2] - bbox[0]) - pad * 1.5
                y = canvas.height - (bbox[3] - bbox[1]) - pad * 1.5
                draw.rounded_rectangle((x - pad * .45, y - pad * .3, canvas.width - pad * .6, canvas.height - pad * .6), radius=8, fill=(0, 0, 0, 150))
                draw.text((x, y), brand_name, font=font, fill=(255, 255, 255, 230))
            canvas.convert("RGB").save(image_path, format="PNG")
        except Exception as exc:
            print(f"[BrandProfileService] Could not apply image mark: {exc}")
