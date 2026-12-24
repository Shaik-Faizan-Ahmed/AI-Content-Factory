from services.format_track_service import FormatTrackService
from services.social_posts_compiler_service import SocialPostsCompilerService
from services.social_posts_full_state_service import SocialPostsFullStateService
from services.social_posts_visual_service import SocialPostsVisualService


class SocialPostsWorkflow:
    def run(self, state):
        try:
            FormatTrackService.update(state.project_id, "social_posts", "generating_posts", "social_posts_content", 35)
            state.posts = SocialPostsCompilerService.build(state)
            SocialPostsFullStateService.save(state)
            FormatTrackService.update(state.project_id, "social_posts", "designing_visuals", "social_posts_visuals", 70)
            state = SocialPostsVisualService.render(state)
            state.status = "completed"
            state.current_step = "completed"
            state.progress = 100
            SocialPostsFullStateService.save(state)
            FormatTrackService.mark_completed(state.project_id, "social_posts")
            return state
        except Exception as exc:
            state.last_error = {"stage": "social_posts_content", "message": str(exc)}
            SocialPostsFullStateService.save(state)
            FormatTrackService.mark_stage_failed(state.project_id, "social_posts", "social_posts_content", str(exc))
            raise

    def render_visuals(self, state):
        try:
            if not state.posts:
                raise ValueError("Generate the Social Posts content first.")
            FormatTrackService.update(state.project_id, "social_posts", "designing_visuals", "social_posts_visuals", 70)
            state = SocialPostsVisualService.render(state)
            state.status = "completed"
            state.current_step = "completed"
            state.progress = 100
            state.last_error = None
            SocialPostsFullStateService.save(state)
            FormatTrackService.mark_completed(state.project_id, "social_posts")
            return state
        except Exception as exc:
            state.last_error = {"stage": "social_posts_visuals", "message": str(exc)}
            SocialPostsFullStateService.save(state)
            FormatTrackService.mark_stage_failed(state.project_id, "social_posts", "social_posts_visuals", str(exc))
            raise
