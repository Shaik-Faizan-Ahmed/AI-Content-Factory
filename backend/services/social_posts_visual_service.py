from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

from services.image_service import ImageService
from services.storage_service import StorageService


class SocialPostsVisualService:
    WIDTH = 1080
    HEIGHT = 1350
    PALETTES = {
        "editorial": ((18, 35, 54), (29, 116, 131), (249, 247, 241)),
        "bold": ((31, 24, 55), (240, 86, 83), (255, 247, 230)),
        "cinematic": ((12, 17, 30), (169, 118, 68), (250, 245, 233)),
        "playful": ((48, 32, 91), (225, 80, 142), (255, 249, 231)),
    }

    @staticmethod
    def _font(size: int, bold: bool = False):
        candidates = (
            [r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\seguisb.ttf"]
            if bold else [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"]
        )
        for candidate in candidates:
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                pass
        return ImageFont.load_default()

    @staticmethod
    def _wrap(draw, text: str, font, max_width: int):
        words = str(text or "").split()
        lines, current = [], ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and draw.textlength(candidate, font=font) > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        return lines

    @classmethod
    def _fallback_background(cls, style: str):
        top, accent, _ = cls.PALETTES.get(style, cls.PALETTES["editorial"])
        image = Image.new("RGB", (cls.WIDTH, cls.HEIGHT), top)
        draw = ImageDraw.Draw(image)
        for y in range(cls.HEIGHT):
            blend = y / cls.HEIGHT
            color = tuple(int(top[i] * (1 - blend * .5) + accent[i] * blend * .5) for i in range(3))
            draw.line((0, y, cls.WIDTH, y), fill=color)
        soft_accent = tuple(int(top[i] * .55 + accent[i] * .45) for i in range(3))
        draw.ellipse((690, -190, 1390, 510), fill=soft_accent)
        draw.ellipse((-330, 820, 500, 1650), fill=soft_accent)
        return image

    @classmethod
    def _render_card(cls, output: Path, heading: str, body: str, index: int, total: int, style: str, artwork_path: Path | None):
        top, accent, light = cls.PALETTES.get(style, cls.PALETTES["editorial"])
        try:
            if artwork_path and artwork_path.exists():
                background = ImageOps.fit(Image.open(artwork_path).convert("RGB"), (cls.WIDTH, cls.HEIGHT))
                background = ImageEnhance.Color(background).enhance(.84)
            else:
                background = cls._fallback_background(style)
        except Exception:
            background = cls._fallback_background(style)

        # A soft dark veil keeps all generated and fallback artwork readable.
        veil = Image.new("RGBA", (cls.WIDTH, cls.HEIGHT), (0, 0, 0, 0))
        veil_draw = ImageDraw.Draw(veil)
        veil_draw.rectangle((0, 510, cls.WIDTH, cls.HEIGHT), fill=(*top, 190))
        veil_draw.rectangle((0, 0, cls.WIDTH, 20), fill=(*accent, 255))
        image = Image.alpha_composite(background.convert("RGBA"), veil)
        draw = ImageDraw.Draw(image)

        small = cls._font(25, True)
        title_font = cls._font(76, True)
        body_font = cls._font(38, False)
        label = f"{index:02d} / {total:02d}" if total > 1 else "SOCIAL POST"
        draw.text((76, 78), label, font=small, fill=(*light, 245))
        draw.rounded_rectangle((76, 598, 210, 608), radius=5, fill=(*accent, 255))

        y = 665
        for line in cls._wrap(draw, heading, title_font, 900)[:4]:
            draw.text((76, y), line, font=title_font, fill=(*light, 255), stroke_width=1, stroke_fill=(0, 0, 0, 50))
            y += 92
        y += 24
        for line in cls._wrap(draw, body, body_font, 900)[:6]:
            draw.text((80, y), line, font=body_font, fill=(235, 240, 246, 255))
            y += 56

        draw.rounded_rectangle((75, 1240, 1005, 1242), radius=1, fill=(*accent, 200))
        output.parent.mkdir(parents=True, exist_ok=True)
        image.convert("RGB").save(output, "PNG", optimize=True)

    @classmethod
    def render(cls, state):
        settings = state.settings or {}
        mode = settings.get("visual_mode", "generate")
        if mode == "text_only":
            return state
        style = settings.get("visual_style", "editorial")
        folder = StorageService.get_project_path(state.project_id) / "social_posts"
        folder.mkdir(parents=True, exist_ok=True)
        topic = state.topic or ""

        for post_number, post in enumerate(state.posts, start=1):
            # Threads and captions refer to an existing asset, so their copy stays text-first.
            slides = post.get("slides") or []
            if slides:
                total = len(slides)
                for slide_number, slide in enumerate(slides, start=1):
                    artwork_path = None
                    if mode == "generate":
                        candidate = folder / f"post_{post_number:02d}_slide_{slide_number:02d}_art.png"
                        prompt = (
                            f"Create a polished editorial social media image background about {topic}. "
                            f"Visual idea: {slide.get('heading','')}. Context: {slide.get('body','')[:220]}. "
                            f"Style: {style}. No text, letters, numbers, logos, watermarks, or UI. "
                            "Leave calm negative space in the lower half for overlaid text. Portrait 4:5 composition."
                        )
                        try:
                            ImageService.generate_image(prompt, candidate, width=900, height=1125, timeout=60)
                            artwork_path = candidate
                        except Exception as exc:
                            print(f"[SocialPostsVisualService] AI artwork failed; using designed background: {exc}")
                    output = folder / f"post_{post_number:02d}_slide_{slide_number:02d}.png"
                    cls._render_card(output, slide.get("heading", ""), slide.get("body", ""), slide_number, total, style, artwork_path)
                    slide["image_path"] = str(output)
            elif post.get("format") in {"single", "post"}:
                artwork_path = None
                if mode == "generate":
                    candidate = folder / f"post_{post_number:02d}_art.png"
                    prompt = (
                        f"Create a premium editorial social media image about {topic}. "
                        f"Image concept: {post.get('title') or post.get('caption','')[:240]}. "
                        f"Visual style: {style}. No text, letters, numbers, logos, watermarks, or UI. Portrait 4:5 composition."
                    )
                    try:
                        ImageService.generate_image(prompt, candidate, width=900, height=1125, timeout=60)
                        artwork_path = candidate
                    except Exception as exc:
                        print(f"[SocialPostsVisualService] AI artwork failed; using designed background: {exc}")
                output = folder / f"post_{post_number:02d}.png"
                cls._render_card(output, post.get("title") or topic, post.get("caption", ""), 1, 1, style, artwork_path)
                post["image_path"] = str(output)
        return state
