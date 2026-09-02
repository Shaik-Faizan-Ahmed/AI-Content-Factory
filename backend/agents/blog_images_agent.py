from models.blog_track_state import BlogTrackState
from services.blog_images_service import BlogImagesService
from services.format_track_service import FormatTrackService


class BlogImagesAgent:

    def run(self, state: BlogTrackState) -> BlogTrackState:

        FormatTrackService.update(
            project_id=state.project_id,
            format="blog",
            status="generating_images",
            current_step="blog_images",
            progress=90,
        )

        print(f"[BlogImagesAgent] Generating cover image for: {state.topic}")

        state.cover_image_path = BlogImagesService.generate_cover(
            project_id=state.project_id,
            topic=state.topic,
            title=state.blog_content.get("title", ""),
        )

        return state
