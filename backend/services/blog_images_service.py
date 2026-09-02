from pathlib import Path

from services.storage_service import StorageService
from services.real_image_service import RealImageService
from services.image_service import ImageService


class BlogImagesService:
    """
    Generates a single cover image for a blog post. Reuses the same
    RealImageService (SerpAPI) -> ImageService (AI generation) fallback
    chain the video track's ImageAgent already relies on, so blog covers
    behave consistently with video scene images rather than introducing a
    second, different image pipeline.
    """

    @staticmethod
    def generate_cover(project_id: str, topic: str, title: str) -> str:
        images_dir = StorageService.get_blog_images_path(project_id)
        output_path = images_dir / "cover.png"

        query = title or topic

        try:
            RealImageService.fetch(query=query, output_path=output_path)
            print(f"[BlogImagesService] Real cover image saved: {output_path}")
            return str(output_path)
        except Exception as e:
            print(f"[BlogImagesService] Real image failed: {e} — falling back to AI.")

        try:
            prompt = f"Editorial blog cover image. {title or topic}. Clean, professional, magazine style. No text. No watermark."
            ImageService.generate_image(prompt=prompt, output_path=output_path)
            print(f"[BlogImagesService] AI cover image saved: {output_path}")
            return str(output_path)
        except Exception as e:
            print(f"[BlogImagesService] AI cover image also failed: {e}")
            return ""
