from services.storage_service import StorageService
from services.image_service import ImageService
from services.real_image_service import RealImageService
from services.brand_profile_service import BrandProfileService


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
            common = BrandProfileService.section(getattr(state, "brand_profile", {}), "common")
            fmt = "social" if hasattr(state, "parent_project_id") else "video"
            video = BrandProfileService.section(getattr(state, "brand_profile", {}), fmt)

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
Brand visual direction: {video.get('visual_style') or common.get('visual_style') or ''}
Brand colors: {video.get('brand_colors') or common.get('brand_colors') or ''}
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
                BrandProfileService.apply_image_mark(str(output_path), getattr(state, "brand_profile", {}))
                thumbnail_paths.append(str(output_path))

        return thumbnail_paths
