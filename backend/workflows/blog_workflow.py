from models.blog_track_state import BlogTrackState
from agents.blog_agent import BlogAgent
from agents.blog_seo_agent import BlogSEOAgent
from agents.blog_images_agent import BlogImagesAgent
from agents.blog_publish_agent import BlogPublishAgent
from services.format_track_service import FormatTrackService
from services.blog_full_state_service import BlogFullStateService
from services.continue_flag_service import ContinueFlagService
from services.stage_audit_service import StageAuditService


class BlogWorkflow:
    """
    Independent pipeline for the blog format track. Runs after the shared
    research + Content Intent Graph stage on the parent project has already
    completed — this workflow never touches research/CIG generation itself,
    it only consumes what ProjectWorkflow seeded it with.
    """

    def __init__(self):
        self.blog_agent = BlogAgent()
        self.blog_seo_agent = BlogSEOAgent()
        self.blog_images_agent = BlogImagesAgent()
        self.blog_publish_agent = BlogPublishAgent()

    def _pause_if_review(self, state: BlogTrackState, stage: str):
        if state.mode == "review":
            FormatTrackService.update(
                project_id=state.project_id,
                format="blog",
                status="awaiting_review",
                current_step=stage,
                progress=state.progress,
            )
            BlogFullStateService.save(state)
            ContinueFlagService.wait_for_continue(state.project_id, stage)

    def _run_stage(self, state: BlogTrackState, stage_name: str, agent) -> BlogTrackState:
        audit = StageAuditService.start(state.project_id, "blog", stage_name)
        try:
            state = agent.run(state)
            state.last_error = None
            StageAuditService.finish(audit, "succeeded")
            return state
        except Exception as e:
            StageAuditService.finish(audit, "failed", str(e))
            error_message = str(e)
            print(f"[BlogWorkflow] Stage '{stage_name}' failed: {error_message}")

            state.last_error = {"stage": stage_name, "message": error_message}
            FormatTrackService.mark_stage_failed(state.project_id, "blog", stage_name, error_message)
            BlogFullStateService.save(state)
            ContinueFlagService.wait_for_continue(state.project_id, stage_name)
            reloaded = BlogFullStateService.load_as_state(state.project_id)
            if reloaded is not None:
                state = reloaded
            return state

    def run_single_stage(self, state: BlogTrackState, stage_name: str) -> BlogTrackState:
        agents_by_stage = {
            "blog_content":    self.blog_agent,
            "blog_seo":        self.blog_seo_agent,
            "blog_images":     self.blog_images_agent,
            "blog_publishing": self.blog_publish_agent,
        }
        agent = agents_by_stage.get(stage_name)
        if agent is None:
            raise ValueError(f"Unknown blog stage for regeneration: {stage_name}")
        return agent.run(state)

    def run_from_stage(self, state: BlogTrackState, from_stage: str) -> BlogTrackState:
        """
        Resume the full blog pipeline starting from `from_stage`. Used by
        the regenerate task after a stage failure so the pipeline continues
        through all remaining stages rather than stopping after one.
        """
        stage_order = ["blog_content", "blog_seo", "blog_images", "blog_publishing"]
        try:
            start = stage_order.index(from_stage)
        except ValueError:
            raise ValueError(f"Unknown blog stage: {from_stage}")

        remaining = stage_order[start:]

        agent_map = {
            "blog_content":    self.blog_agent,
            "blog_seo":        self.blog_seo_agent,
            "blog_images":     self.blog_images_agent,
            "blog_publishing": self.blog_publish_agent,
        }

        try:
            for stage_name in remaining:
                if stage_name == "blog_publishing":
                    if state.mode == "review" and not state.defer_publishing:
                        FormatTrackService.update(
                            project_id=state.project_id,
                            format="blog",
                            status="awaiting_publish",
                            current_step="blog_publishing",
                            progress=98,
                        )
                        BlogFullStateService.save(state)
                        ContinueFlagService.wait_for_continue(state.project_id, "blog_publishing")
                    if not state.defer_publishing:
                        state = self._run_stage(state, stage_name, agent_map[stage_name])
                else:
                    state = self._run_stage(state, stage_name, agent_map[stage_name])
                    self._pause_if_review(state, stage_name)
                BlogFullStateService.save(state)

            if state.publish_data.get("platforms"):
                FormatTrackService.mark_published(state.project_id, "blog")
            else:
                FormatTrackService.mark_completed(state.project_id, "blog")
            BlogFullStateService.save(state)
            return state

        except Exception:
            FormatTrackService.mark_failed(state.project_id, "blog")
            raise

    def run(self, state: BlogTrackState) -> BlogTrackState:
        try:
            state = self._run_stage(state, "blog_content", self.blog_agent)
            BlogFullStateService.save(state)
            self._pause_if_review(state, "blog_content")

            state = self._run_stage(state, "blog_seo", self.blog_seo_agent)
            BlogFullStateService.save(state)
            self._pause_if_review(state, "blog_seo")

            state = self._run_stage(state, "blog_images", self.blog_images_agent)
            BlogFullStateService.save(state)
            self._pause_if_review(state, "blog_images")

            if state.mode == "review" and not state.defer_publishing:
                FormatTrackService.update(
                    project_id=state.project_id,
                    format="blog",
                    status="awaiting_publish",
                    current_step="blog_publishing",
                    progress=98,
                )
                BlogFullStateService.save(state)
                ContinueFlagService.wait_for_continue(state.project_id, "blog_publishing")

            if not state.defer_publishing:
                state = self._run_stage(state, "blog_publishing", self.blog_publish_agent)
                BlogFullStateService.save(state)

            if state.publish_data.get("platforms"):
                FormatTrackService.mark_published(state.project_id, "blog")
            else:
                FormatTrackService.mark_completed(state.project_id, "blog")
            BlogFullStateService.save(state)

            return state

        except Exception:
            FormatTrackService.mark_failed(state.project_id, "blog")
            raise
