from models.blog_track_state import BlogTrackState
from services.blog_publish_service import BlogPublishService
from services.format_track_service import FormatTrackService


class BlogPublishAgent:

    def run(self, state: BlogTrackState) -> BlogTrackState:

        FormatTrackService.update(
            project_id=state.project_id,
            format="blog",
            status="publishing",
            current_step="blog_publishing",
            progress=98,
        )

        print(f"[BlogPublishAgent] Publishing blog post for: {state.topic}")

        state.publish_data = BlogPublishService.publish(state)

        return state
