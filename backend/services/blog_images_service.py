import base64
import io
import re
from pathlib import Path
from PIL import Image

from services.storage_service import StorageService
from services.real_image_service import RealImageService
from services.image_service import ImageService
from services.brand_profile_service import BrandProfileService


class BlogImagesService:
    """
    Creates or saves a single blog cover according to the user's selected
    mode (AI, uploaded, online search, or skip).
    """

    @staticmethod
    def prepare_uploaded_cover(project_id: str, settings: dict) -> dict:
        """Store an uploaded image in managed project storage before queuing the Celery task."""
        prepared = dict(settings or {})
        if prepared.get("image_mode") != "upload":
            prepared.pop("image_data", None)
            prepared.pop("uploaded_image_path", None)
            return prepared
        data_url = prepared.get("image_data", "")
        match = re.fullmatch(r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=]+)", data_url or "")
        if not match:
            raise ValueError("Uploaded cover image is missing or has an unsupported format.")
        raw = base64.b64decode(match.group(2), validate=True)
        if len(raw) > 8 * 1024 * 1024:
            raise ValueError("Uploaded cover image must be 8 MB or smaller.")
        output_path = StorageService.get_blog_images_path(project_id) / "cover.png"
        with Image.open(io.BytesIO(raw)) as image:
            if image.width * image.height > 50_000_000:
                raise ValueError("Uploaded cover image dimensions are too large.")
            image.convert("RGB").save(output_path, format="PNG")
        prepared["uploaded_image_path"] = str(output_path)
        prepared["image_data"] = ""
        return prepared

    @staticmethod
    def generate_cover(project_id: str, topic: str, title: str, settings: dict | None = None,
                       brand_profile: dict | None = None) -> tuple[str, dict]:
        settings = settings or {}
        images_dir = StorageService.get_blog_images_path(project_id)
        output_path = images_dir / "cover.png"
        mode = settings.get("image_mode", "generate")
        attribution = settings.get("image_attribution") or {}
        if mode == "skip":
            return "", {}
        if mode == "upload":
            uploaded_path = Path(settings.get("uploaded_image_path", "")).resolve()
            if uploaded_path != output_path.resolve() or not uploaded_path.is_file():
                raise ValueError("Uploaded cover image was not prepared in project storage.")
            BrandProfileService.apply_image_mark(str(output_path), brand_profile)
            return str(output_path), {"kind": "uploaded"}
        if mode == "web":
            image_url = settings.get("image_url", "")
            if image_url:
                # Support projects created with the previous choose-an-image UI.
                query = settings.get("image_search_query") or title or topic
                RealImageService.fetch_selected(query, image_url, output_path)
                BrandProfileService.apply_image_mark(str(output_path), brand_profile)
                return str(output_path), attribution

            queries = settings.get("image_search_queries") or []
            if isinstance(queries, str):
                queries = [queries]
            if not queries and settings.get("image_search_query"):
                queries = [settings["image_search_query"]]
            if not queries:
                queries = [topic]

            failures = []
            unique_queries = dict.fromkeys(str(item).strip() for item in queries if str(item).strip())
            for query in list(unique_queries)[:8]:
                try:
                    candidates = RealImageService.search_images(query, limit=8)
                except Exception as e:
                    failures.append(f"{query}: {e}")
                    continue
                for candidate in candidates[:3]:
                    try:
                        RealImageService.fetch_selected(query, candidate["image_url"], output_path)
                        BrandProfileService.apply_image_mark(str(output_path), brand_profile)
                        return str(output_path), candidate
                    except Exception as e:
                        failures.append(f"{query}: {e}")

            detail = "; ".join(failures[-3:])
            message = "No usable reuse-filtered cover image was found for the saved search phrases."
            if detail:
                message += f" {detail}"
            raise ValueError(message)

        if mode != "generate":
            raise ValueError(f"Unsupported blog cover image mode: {mode}")

        try:
            common = BrandProfileService.section(brand_profile, "common")
            blog = BrandProfileService.section(brand_profile, "blog")
            prompt = f"Editorial blog cover image. {title or topic}. Clean, professional, magazine style. No text. No watermark. Brand visual direction: {blog.get('visual_style') or common.get('visual_style') or ''}. Brand colors: {common.get('brand_colors') or ''}."
            ImageService.generate_image(prompt=prompt, output_path=output_path)
            BrandProfileService.apply_image_mark(str(output_path), brand_profile)
            print(f"[BlogImagesService] AI cover image saved: {output_path}")
            return str(output_path), {"kind": "ai_generated"}
        except Exception as e:
            print(f"[BlogImagesService] AI cover image also failed: {e}")
            return "", {}

    @staticmethod
    def search_images(query: str) -> list[dict]:
        return RealImageService.search_images(query)
