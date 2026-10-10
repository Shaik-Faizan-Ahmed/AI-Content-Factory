import base64
import io
import re
from pathlib import Path
from PIL import Image

from services.storage_service import StorageService
from services.real_image_service import RealImageService
from services.image_service import ImageService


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
    def generate_cover(project_id: str, topic: str, title: str, settings: dict | None = None) -> tuple[str, dict]:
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
            return str(output_path), {"kind": "uploaded"}
        if mode == "web":
            image_url = settings.get("image_url", "")
            if not image_url:
                raise ValueError("Choose an online image before generating the blog.")
            query = settings.get("image_search_query") or title or topic
            RealImageService.fetch_selected(query, image_url, output_path)
            return str(output_path), attribution

        try:
            prompt = f"Editorial blog cover image. {title or topic}. Clean, professional, magazine style. No text. No watermark."
            ImageService.generate_image(prompt=prompt, output_path=output_path)
            print(f"[BlogImagesService] AI cover image saved: {output_path}")
            return str(output_path), {"kind": "ai_generated"}
        except Exception as e:
            print(f"[BlogImagesService] AI cover image also failed: {e}")
            return "", {}

    @staticmethod
    def search_images(query: str) -> list[dict]:
        return RealImageService.search_images(query)
