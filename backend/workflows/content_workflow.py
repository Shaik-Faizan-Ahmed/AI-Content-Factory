from models.project_state import ProjectState
from agents.script_agent import ScriptAgent
from agents.scene_planner_agent import ScenePlannerAgent
from agents.image_agent import ImageAgent
from agents.voice_agent import VoiceAgent
from agents.subtitle_agent import SubtitleAgent
from agents.video_agent import VideoAgent
from agents.thumbnail_agent import ThumbnailAgent
from agents.seo_agent import SEOAgent
from agents.publish_agent import PublishAgent
from services.project_status_service import ProjectStatusService
from services.project_full_state_service import ProjectFullStateService
from services.continue_flag_service import ContinueFlagService
from services.stage_audit_service import StageAuditService


class ContentWorkflow:

    def __init__(self):
        self.script_agent        = ScriptAgent()
        self.scene_planner_agent = ScenePlannerAgent()
        self.image_agent         = ImageAgent()
        self.voice_agent         = VoiceAgent()
        self.subtitle_agent      = SubtitleAgent()
        self.video_agent         = VideoAgent()
        self.thumbnail_agent     = ThumbnailAgent()
        self.seo_agent           = SEOAgent()
        self.publish_agent       = PublishAgent()

    def _pause_if_review(self, state: ProjectState, stage: str):
        if state.mode == "review":
            ProjectStatusService.update(
                project_id=state.project_id,
                status="awaiting_review",
                current_step=stage,
                progress=state.progress,
            )
            ProjectFullStateService.save(state)
            ContinueFlagService.wait_for_continue(state.project_id, stage)

    def run_single_stage(self, state: ProjectState, stage_name: str) -> ProjectState:
        agents_by_stage = {
            "script":               self.script_agent,
            "scene_planning":       self.scene_planner_agent,
            "image_generation":     self.image_agent,
            "voice_generation":     self.voice_agent,
            "video_review":         self.video_agent,
            "thumbnail_generation": self.thumbnail_agent,
            "seo_generation":       self.seo_agent,
        }
        agent = agents_by_stage.get(stage_name)
        if agent is None:
            raise ValueError(f"Unknown stage for regeneration: {stage_name}")
        return agent.run(state)

    def _run_stage(self, state: ProjectState, stage_name: str, agent) -> ProjectState:
        audit = StageAuditService.start(state.project_id, "video", stage_name)
        try:
            state = agent.run(state)
            state.last_error = None
            StageAuditService.finish(audit, "succeeded")
            return state
        except Exception as e:
            StageAuditService.finish(audit, "failed", str(e))
            error_message = str(e)
            print(f"[ContentWorkflow] Stage '{stage_name}' failed: {error_message}")

            state.last_error = {"stage": stage_name, "message": error_message}
            ProjectStatusService.mark_stage_failed(state.project_id, stage_name, error_message)
            ProjectFullStateService.save(state)
            ContinueFlagService.wait_for_continue(state.project_id, stage_name)
            reloaded = ProjectFullStateService.load_as_state(state.project_id)
            if reloaded is not None:
                state = reloaded
            return state

    def run(self, state: ProjectState):
        """
        Runs the video-specific stages only (script → publish). Assumes
        state.research and state.content_intent_graph are already populated
        — that shared upstream stage now lives in ProjectWorkflow and runs
        once per project before any format track (video, blog, ...) is
        fanned out to its own independent pipeline.
        """
        try:
            state = self._run_stage(state, "script", self.script_agent)
            ProjectFullStateService.save(state)
            self._pause_if_review(state, "script")

            state = self._run_stage(state, "scene_planning", self.scene_planner_agent)
            ProjectFullStateService.save(state)
            self._pause_if_review(state, "scene_planning")

            state = self._run_stage(state, "image_generation", self.image_agent)
            ProjectFullStateService.save(state)
            self._pause_if_review(state, "image_generation")

            state = self._run_stage(state, "voice_generation", self.voice_agent)
            ProjectFullStateService.save(state)
            self._pause_if_review(state, "voice_generation")

            ProjectStatusService.update(state.project_id, "assembling_video", "video_review", 80)
            audit = StageAuditService.start(state.project_id, "video", "subtitle_generation")
            try:
                state = self.subtitle_agent.run(state)
                StageAuditService.finish(audit, "succeeded")
            except Exception as exc:
                StageAuditService.finish(audit, "failed", str(exc))
                raise
            ProjectFullStateService.save(state)

            state = self._run_stage(state, "video_review", self.video_agent)
            ProjectFullStateService.save(state)
            self._pause_if_review(state, "video_review")

            state = self._run_stage(state, "thumbnail_generation", self.thumbnail_agent)
            ProjectFullStateService.save(state)
            self._pause_if_review(state, "thumbnail_generation")

            state = self._run_stage(state, "seo_generation", self.seo_agent)
            ProjectFullStateService.save(state)
            self._pause_if_review(state, "seo_generation")

            if state.mode == "review" and not state.defer_publishing:
                ProjectStatusService.update(
                    project_id=state.project_id,
                    status="awaiting_publish",
                    current_step="publishing",
                    progress=99,
                )
                ProjectFullStateService.save(state)
                ContinueFlagService.wait_for_continue(state.project_id, "publishing")

            if not state.defer_publishing:
                ProjectStatusService.update(state.project_id, "publishing", "publishing", 99)
                state = self.publish_agent.run(state)
            if state.publish_data.get("platforms"):
                ProjectStatusService.mark_published(state.project_id)
            else:
                ProjectStatusService.mark_completed(state.project_id)
            ProjectFullStateService.save(state)

            return state

        except Exception:
            ProjectStatusService.mark_failed(state.project_id)
            raise
