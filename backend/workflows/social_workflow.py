from models.social_track_state import SocialTrackState
from agents.script_agent import ScriptAgent
from agents.scene_planner_agent import ScenePlannerAgent
from agents.image_agent import ImageAgent
from agents.voice_agent import VoiceAgent
from agents.subtitle_agent import SubtitleAgent
from agents.video_agent import VideoAgent
from agents.thumbnail_agent import ThumbnailAgent
from agents.seo_agent import SEOAgent
from agents.publish_agent import PublishAgent
from services.format_track_service import FormatTrackService
from services.social_full_state_service import SocialFullStateService
from services.continue_flag_service import ContinueFlagService
from services.stage_audit_service import StageAuditService


class SocialWorkflow:
    """
    Independent pipeline for the Social format track — a YT-Shorts/Reels
    style vertical clip. Runs after the shared research + CIG stage on the
    parent project has already completed.

    Deliberately reuses the exact same agents ContentWorkflow uses for the
    long-form Video track (Script, ScenePlanner, Image, Voice, Subtitle,
    Video, Thumbnail, SEO, Publish) completely unmodified — they only read
    and write attributes by name, so SocialTrackState works as a drop-in
    replacement for ProjectState as long as it carries the same names.
    What makes this track different is entirely in SocialTrackState's own
    forced defaults (duration=30, aspect_ratio="9:16", caption_style=
    "centered") plus the small conditional additions in SubtitleAgent/
    VideoAgent that react to caption_style.

    Stage names here are prefixed "social_" — never reusing Video's own
    stage names — so FormatTrack rows and ContinueFlagService flag files
    (both keyed by state.parent_project_id, the real project id) never
    collide with the real Video track's own stages running in parallel on
    that same real project.
    """

    STAGE_ORDER = [
        "social_script",
        "social_scene_planning",
        "social_image_generation",
        "social_voice_generation",
        "social_video_assembly",
        "social_thumbnail_generation",
        "social_seo_generation",
        "social_publishing",
    ]

    # Mirrors the progress numbers each reused agent would normally report
    # via its own (now harmless, since state.project_id doesn't exist in
    # the Project table) ProjectStatusService call — reproduced here via
    # FormatTrackService so the social FormatTrack row still gets granular
    # in-progress updates during normal (non-paused, non-failed) execution.
    STAGE_STATUS = {
        "social_script":               ("writing_script",        20),
        "social_scene_planning":       ("planning_scenes",       30),
        "social_image_generation":     ("generating_images",     50),
        "social_voice_generation":     ("generating_voice",      65),
        "social_video_assembly":       ("assembling_video",      80),
        "social_thumbnail_generation": ("generating_thumbnail",  95),
        "social_seo_generation":       ("generating_seo",        95),
        "social_publishing":           ("ready_to_publish",      99),
    }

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

        self.agent_map = {
            "social_script":               self.script_agent,
            "social_scene_planning":       self.scene_planner_agent,
            "social_image_generation":     self.image_agent,
            "social_voice_generation":     self.voice_agent,
            "social_video_assembly":       self.video_agent,
            "social_thumbnail_generation": self.thumbnail_agent,
            "social_seo_generation":       self.seo_agent,
            "social_publishing":           self.publish_agent,
        }

    def _mark_stage_start(self, state: SocialTrackState, stage: str):
        status, progress = self.STAGE_STATUS.get(stage, ("processing", state.progress))
        FormatTrackService.update(
            project_id=state.parent_project_id,
            format="social",
            status=status,
            current_step=stage,
            progress=progress,
        )

    def _pause_if_review(self, state: SocialTrackState, stage: str):
        if state.mode == "review":
            FormatTrackService.update(
                project_id=state.parent_project_id,
                format="social",
                status="awaiting_review",
                current_step=stage,
                progress=state.progress,
            )
            SocialFullStateService.save(state)
            ContinueFlagService.wait_for_continue(state.parent_project_id, stage)

    def _run_stage(self, state: SocialTrackState, stage_name: str, agent) -> SocialTrackState:
        audit = StageAuditService.start(state.parent_project_id, "social", stage_name)
        self._mark_stage_start(state, stage_name)
        try:
            state = agent.run(state)
            state.last_error = None
            StageAuditService.finish(audit, "succeeded")
            return state
        except Exception as e:
            StageAuditService.finish(audit, "failed", str(e))
            error_message = str(e)
            print(f"[SocialWorkflow] Stage '{stage_name}' failed: {error_message}")

            state.last_error = {"stage": stage_name, "message": error_message}
            FormatTrackService.mark_stage_failed(state.parent_project_id, "social", stage_name, error_message)
            SocialFullStateService.save(state)
            ContinueFlagService.wait_for_continue(state.parent_project_id, stage_name)
            reloaded = SocialFullStateService.load_as_state(state.parent_project_id)
            if reloaded is not None:
                state = reloaded
            return state

    def run_single_stage(self, state: SocialTrackState, stage_name: str) -> SocialTrackState:
        agent = self.agent_map.get(stage_name)
        if agent is None:
            raise ValueError(f"Unknown social stage for regeneration: {stage_name}")
        return agent.run(state)

    def run_from_stage(self, state: SocialTrackState, from_stage: str) -> SocialTrackState:
        """
        Resume the full social pipeline starting from `from_stage`. Used by
        the regenerate task after a stage failure so the pipeline continues
        through all remaining stages rather than stopping after one.
        """
        try:
            start = self.STAGE_ORDER.index(from_stage)
        except ValueError:
            raise ValueError(f"Unknown social stage: {from_stage}")

        remaining = self.STAGE_ORDER[start:]

        try:
            for stage_name in remaining:
                if stage_name == "social_video_assembly":
                    # Subtitle generation has no review pause of its own —
                    # mirrors ContentWorkflow, which runs SubtitleAgent
                    # directly between voice_generation and video_review.
                    self._mark_stage_start(state, "social_video_assembly")
                    audit = StageAuditService.start(state.parent_project_id, "social", "social_subtitle_generation")
                    try:
                        state = self.subtitle_agent.run(state)
                        StageAuditService.finish(audit, "succeeded")
                    except Exception as exc:
                        StageAuditService.finish(audit, "failed", str(exc))
                        raise
                    SocialFullStateService.save(state)
                    state = self._run_stage(state, stage_name, self.agent_map[stage_name])
                    self._pause_if_review(state, stage_name)
                elif stage_name == "social_publishing":
                    if state.mode == "review" and not state.defer_publishing:
                        FormatTrackService.update(
                            project_id=state.parent_project_id,
                            format="social",
                            status="awaiting_publish",
                            current_step="social_publishing",
                            progress=99,
                        )
                        SocialFullStateService.save(state)
                        ContinueFlagService.wait_for_continue(state.parent_project_id, "social_publishing")
                    if not state.defer_publishing:
                        state = self._run_stage(state, stage_name, self.agent_map[stage_name])
                else:
                    state = self._run_stage(state, stage_name, self.agent_map[stage_name])
                    self._pause_if_review(state, stage_name)
                SocialFullStateService.save(state)

            if state.publish_data.get("platforms"):
                FormatTrackService.mark_published(state.parent_project_id, "social")
            else:
                FormatTrackService.mark_completed(state.parent_project_id, "social")
            SocialFullStateService.save(state)
            return state

        except Exception:
            FormatTrackService.mark_failed(state.parent_project_id, "social")
            raise

    def run(self, state: SocialTrackState) -> SocialTrackState:
        try:
            state = self._run_stage(state, "social_script", self.script_agent)
            SocialFullStateService.save(state)
            self._pause_if_review(state, "social_script")

            state = self._run_stage(state, "social_scene_planning", self.scene_planner_agent)
            SocialFullStateService.save(state)
            self._pause_if_review(state, "social_scene_planning")

            state = self._run_stage(state, "social_image_generation", self.image_agent)
            SocialFullStateService.save(state)
            self._pause_if_review(state, "social_image_generation")

            state = self._run_stage(state, "social_voice_generation", self.voice_agent)
            SocialFullStateService.save(state)
            self._pause_if_review(state, "social_voice_generation")

            self._mark_stage_start(state, "social_video_assembly")
            audit = StageAuditService.start(state.parent_project_id, "social", "social_subtitle_generation")
            try:
                state = self.subtitle_agent.run(state)
                StageAuditService.finish(audit, "succeeded")
            except Exception as exc:
                StageAuditService.finish(audit, "failed", str(exc))
                raise
            SocialFullStateService.save(state)

            state = self._run_stage(state, "social_video_assembly", self.video_agent)
            SocialFullStateService.save(state)
            self._pause_if_review(state, "social_video_assembly")

            state = self._run_stage(state, "social_thumbnail_generation", self.thumbnail_agent)
            SocialFullStateService.save(state)
            self._pause_if_review(state, "social_thumbnail_generation")

            state = self._run_stage(state, "social_seo_generation", self.seo_agent)
            SocialFullStateService.save(state)
            self._pause_if_review(state, "social_seo_generation")

            if state.mode == "review" and not state.defer_publishing:
                FormatTrackService.update(
                    project_id=state.parent_project_id,
                    format="social",
                    status="awaiting_publish",
                    current_step="social_publishing",
                    progress=99,
                )
                SocialFullStateService.save(state)
                ContinueFlagService.wait_for_continue(state.parent_project_id, "social_publishing")

            if not state.defer_publishing:
                state = self.publish_agent.run(state)
            if state.publish_data.get("platforms"):
                FormatTrackService.mark_published(state.parent_project_id, "social")
            else:
                FormatTrackService.mark_completed(state.parent_project_id, "social")
            SocialFullStateService.save(state)

            return state

        except Exception:
            FormatTrackService.mark_failed(state.parent_project_id, "social")
            raise
