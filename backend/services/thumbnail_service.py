from services.storage_service import StorageService
from services.image_service import ImageService
from services.real_image_service import RealImageService


class ThumbnailService:

    @staticmethod
    def generate(state):
        thumbnail_dir = StorageService.get_thumbnail_path(state.project_id)
        count         = 3 if state.mode == "review" else 1
        use_real      = getattr(state, "image_source", "ai") == "real"
        thumbnail_paths = []

        for i in range(1, count + 1):
            output_path = thumbnail_dir / f"thumbnail_{i}.png"
            success     = False

            if use_real:
                try:
                    # Use the topic directly — it's already the best search query
                    query = state.topic
                    RealImageService.fetch(query=query, output_path=output_path)
                    print(f"[ThumbnailService] Real thumbnail {i} saved: {output_path}")
                    success = True
                except Exception as e:
                    print(f"[ThumbnailService] Real thumbnail {i} failed: {e} — falling back to AI.")

            if not success:
                try:
                    prompt = f"""
Professional YouTube Thumbnail
Topic: {state.topic}
Style variation {i}
Bright colors
High contrast
Eye catching
Professional
Click worthy
No text
"""
                    ImageService.generate_image(prompt=prompt, output_path=output_path)
                    print(f"[ThumbnailService] AI thumbnail {i} saved: {output_path}")
                    success = True
                except Exception as e:
                    print(f"[ThumbnailService] AI thumbnail {i} also failed: {e}")

            if success:
                thumbnail_paths.append(str(output_path))

        return thumbnail_paths
