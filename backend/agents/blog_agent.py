from models.blog_track_state import BlogTrackState
from services.blog_compiler_service import BlogCompilerService
from services.format_track_service import FormatTrackService


class BlogAgent:

    def run(self, state: BlogTrackState) -> BlogTrackState:

        FormatTrackService.update(
            project_id=state.project_id,
            format="blog",
            status="writing_blog",
            current_step="blog_content",
            progress=50,
        )

        print(f"[BlogAgent] Compiling blog post for: {state.topic}")

        state.blog_content = BlogCompilerService.build(
            topic=state.topic,
            cig=state.content_intent_graph,
            research=state.research,
            ai_model=state.ai_model,
            language=state.language,
            sources=state.sources,
            settings=state.blog_settings,
            brand_profile=state.brand_profile,
        )

        print(f"[BlogAgent] Blog compiled — title: {state.blog_content.get('title', '')[:60]}...")

        return state
