from models.blog_track_state import BlogTrackState
from services.blog_seo_service import BlogSEOService
from services.format_track_service import FormatTrackService


class BlogSEOAgent:

    def run(self, state: BlogTrackState) -> BlogTrackState:

        FormatTrackService.update(
            project_id=state.project_id,
            format="blog",
            status="generating_seo",
            current_step="blog_seo",
            progress=75,
        )

        print(f"[BlogSEOAgent] Generating SEO metadata for: {state.topic}")

        state.seo = BlogSEOService.generate(blog_content=state.blog_content, brand_profile=state.brand_profile)

        print(f"[BlogSEOAgent] SEO ready — slug: {state.seo.get('slug', '')}")

        return state
