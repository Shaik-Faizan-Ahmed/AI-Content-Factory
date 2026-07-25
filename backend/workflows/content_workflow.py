from models.project_state import ProjectState
from agents.research_agent import ResearchAgent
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


class ContentWorkflow:

    def __init__(self):
        self.research_agent = ResearchAgent()
        self.script_agent = ScriptAgent()
        self.scene_planner_agent = ScenePlannerAgent()
        self.image_agent = ImageAgent()
        self.voice_agent = VoiceAgent()
        self.subtitle_agent = SubtitleAgent()
        self.video_agent = VideoAgent()
        self.thumbnail_agent = ThumbnailAgent()
        self.seo_agent = SEOAgent()
        self.publish_agent = PublishAgent()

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
            "research": self.research_agent,
            "script": self.script_agent,
            "scene_planning": self.scene_planner_agent,
            "image_generation": self.image_agent,
            "voice_generation": self.voice_agent,
            "video_review": self.video_agent,
            "thumbnail_generation": self.thumbnail_agent,
            "seo_generation": self.seo_agent,
        }
        agent = agents_by_stage.get(stage_name)
        if agent is None:
            raise ValueError(f"Unknown stage for regeneration: {stage_name}")
        return agent.run(state)

    def _run_stage(self, state: ProjectState, stage_name: str, agent):
        """
        Run a single pipeline stage with graceful degradation.

        On success: clears any previous error on the state and returns it.

        On failure: the project is NOT hard-failed. The failure is persisted
        (state.last_error + status='stage_failed' at this exact stage) and
        the workflow thread blocks on the SAME continue-flag mechanism the
        existing POST /projects/{id}/regenerate endpoint already uses for
        this stage name. Once the user regenerates the stage from the
        frontend, that endpoint reruns the agent, saves the new state, and
        sets this flag -- which wakes this thread up. We then reload the
        persisted state (now containing the regenerated output) and continue
        the pipeline from the next stage.

        This applies regardless of Autopilot/Review mode: a broken stage
        always needs a human to fix it, autopilot just means no *successful*
        stage stops for approval.

        If nothing happens within the wait timeout (1 hour), the resulting
        TimeoutError propagates up to run()'s outer try/except, which
        hard-fails the project as a last resort.
        """
        try:
            state = agent.run(state)
            state.last_error = None
            return state
        except Exception as e:
            error_message = str(e)
            print(f"[ContentWorkflow] Stage '{stage_name}' failed: {error_message}")

            state.last_error = {"stage": stage_name, "message": error_message}
            ProjectStatusService.mark_stage_failed(state.project_id, stage_name, error_message)
            ProjectFullStateService.save(state)

            ContinueFlagService.wait_for_continue(state.project_id, stage_name)

            reloaded_state = ProjectFullStateService.load_as_state(state.project_id)
            if reloaded_state is not None:
                state = reloaded_state
            return state

    def run(self, state: ProjectState):
        try:
            state = self._run_stage(state, "research", self.research_agent)
            ProjectFullStateService.save(state)
            self._pause_if_review(state, "research")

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

            state = self.subtitle_agent.run(state)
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

            ProjectStatusService.update(
                project_id=state.project_id,
                status="awaiting_publish",
                current_step="publishing",
                progress=99,
            )
            ProjectFullStateService.save(state)
            ContinueFlagService.wait_for_continue(state.project_id, "publishing")

            state = self.publish_agent.run(state)
            ProjectStatusService.mark_completed(state.project_id)
            ProjectFullStateService.save(state)

            return state

        except Exception:
            ProjectStatusService.mark_failed(state.project_id)
            raise
