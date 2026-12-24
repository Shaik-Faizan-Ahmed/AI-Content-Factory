from models.podcast_track_state import PodcastTrackState
from agents.podcast_script_agent import PodcastScriptAgent
from agents.podcast_voice_agent import PodcastVoiceAgent
from agents.podcast_export_agent import PodcastExportAgent
from agents.thumbnail_agent import ThumbnailAgent
from agents.seo_agent import SEOAgent
from agents.podcast_publish_agent import PodcastPublishAgent
from services.format_track_service import FormatTrackService
from services.podcast_full_state_service import PodcastFullStateService
from services.continue_flag_service import ContinueFlagService
from services.stage_audit_service import StageAuditService


class PodcastWorkflow:
    """
    Independent pipeline for the Podcast format track -- a two-host
    audio-only dialogue episode. Runs after the shared research + CIG
    stage on the parent project has already completed.

    Unlike Social (which reuses Video's agents unmodified), Podcast has
    its own dedicated agents -- PodcastScriptAgent (two-host dialogue via
    PodcastScriptService), PodcastVoiceAgent (per-host Piper synthesis +
    stitching via PodcastAudioService), and PodcastPublishAgent (local MP3
    deliverable, Spotify scaffolded but not active) -- because the generic
    Video agents have no notion of two alternating hosts. It still reuses
    the generic ThumbnailAgent (cover art) and SEOAgent unmodified, the
    same way Social does, since those two stages have no podcast-specific
    logic worth a dedicated agent for.

    state.project_id is the REAL project id throughout (no Social-style
    namespaced id) -- every dedicated podcast agent, PodcastFullStateService,
    and StorageService.get_podcast_path() all key off it directly. The one
    known rough edge this creates: ThumbnailAgent and SEOAgent each call
    ProjectStatusService.update(project_id=state.project_id, ...)
    internally (inherited from the Video pipeline), which briefly writes
    podcast-stage status text into the real Project DB row -- the same row
    the Video track's own status displays from -- if Podcast and Video are
    both running in parallel on the same project. This is cosmetic (status
    text only, overwritten again by whichever track's _run_stage runs
    next) rather than data loss, but it is a real, not-yet-fixed quirk of
    reusing these two agents unmodified.

    Stage names are prefixed "podcast_" so FormatTrack rows and
    ContinueFlagService flag files (both keyed by state.project_id, the
    real project id) never collide with Video/Social/Blog running on the
    same project.
    """

    STAGE_ORDER = [
        "podcast_script",
        "podcast_voice_generation",
        "podcast_audio_export",
        "podcast_thumbnail_generation",
        "podcast_seo_generation",
        "podcast_publishing",
    ]

    STAGE_STATUS = {
        "podcast_script":               ("writing_script",       20),
        "podcast_voice_generation":     ("generating_voice",     50),
        "podcast_audio_export":         ("exporting_audio",      70),
        "podcast_thumbnail_generation": ("generating_thumbnail", 85),
        "podcast_seo_generation":       ("generating_seo",       95),
        "podcast_publishing":           ("ready_to_publish",     99),
    }

    def __init__(self):
        self.script_agent    = PodcastScriptAgent()
        self.voice_agent     = PodcastVoiceAgent()
        self.export_agent    = PodcastExportAgent()
        self.thumbnail_agent = ThumbnailAgent()
        self.seo_agent       = SEOAgent()
        self.publish_agent   = PodcastPublishAgent()

        self.agent_map = {
            "podcast_script":               self.script_agent,
            "podcast_voice_generation":     self.voice_agent,
            "podcast_audio_export":         self.export_agent,
            "podcast_thumbnail_generation": self.thumbnail_agent,
            "podcast_seo_generation":       self.seo_agent,
            "podcast_publishing":           self.publish_agent,
        }

    @staticmethod
    def _mark_done(state: PodcastTrackState):
        """
        'published' if the publish stage produced a deliverable (the MP3
        download, or a platform URL once Spotify/RSS is live); otherwise
        'completed' -- same distinction the blog track makes.
        """
        if (state.publish_data or {}).get("platforms"):
            FormatTrackService.mark_published(state.project_id, "podcast")
        else:
            FormatTrackService.mark_completed(state.project_id, "podcast")

    def _mark_stage_start(self, state: PodcastTrackState, stage: str):
        status, progress = self.STAGE_STATUS.get(stage, ("processing", state.progress))
        FormatTrackService.update(
            project_id=state.project_id,
            format="podcast",
            status=status,
            current_step=stage,
            progress=progress,
        )

    def _pause_if_review(self, state: PodcastTrackState, stage: str):
        if state.mode == "review":
            FormatTrackService.update(
                project_id=state.project_id,
                format="podcast",
                status="awaiting_review",
                current_step=stage,
                progress=state.progress,
            )
            PodcastFullStateService.save(state)
            ContinueFlagService.wait_for_continue(state.project_id, stage)

    def _run_stage(self, state: PodcastTrackState, stage_name: str, agent) -> PodcastTrackState:
        self._mark_stage_start(state, stage_name)
        audit = StageAuditService.start(state.project_id, "podcast", stage_name)
        try:
            state = agent.run(state)
            state.last_error = None
            StageAuditService.finish(audit, "succeeded")
            return state
        except Exception as e:
            StageAuditService.finish(audit, "failed", str(e))
            error_message = str(e)
            print(f"[PodcastWorkflow] Stage '{stage_name}' failed: {error_message}")

            state.last_error = {"stage": stage_name, "message": error_message}
            FormatTrackService.mark_stage_failed(state.project_id, "podcast", stage_name, error_message)
            PodcastFullStateService.save(state)
            ContinueFlagService.wait_for_continue(state.project_id, stage_name)
            reloaded = PodcastFullStateService.load_as_state(state.project_id)
            if reloaded is not None:
                state = reloaded
            return state

    def run_single_stage(self, state: PodcastTrackState, stage_name: str) -> PodcastTrackState:
        agent = self.agent_map.get(stage_name)
        if agent is None:
            raise ValueError(f"Unknown podcast stage for regeneration: {stage_name}")
        return agent.run(state)

    def run_from_stage(self, state: PodcastTrackState, from_stage: str) -> PodcastTrackState:
        """
        Resume the full podcast pipeline starting from `from_stage`. Used
        by the regenerate task after a stage failure so the pipeline
        continues through all remaining stages rather than stopping after
        one.
        """
        try:
            start = self.STAGE_ORDER.index(from_stage)
        except ValueError:
            raise ValueError(f"Unknown podcast stage: {from_stage}")

        remaining = self.STAGE_ORDER[start:]

        try:
            for stage_name in remaining:
                if stage_name == "podcast_publishing":
                    if state.mode == "review":
                        FormatTrackService.update(
                            project_id=state.project_id,
                            format="podcast",
                            status="awaiting_publish",
                            current_step="podcast_publishing",
                            progress=99,
                        )
                        PodcastFullStateService.save(state)
                        ContinueFlagService.wait_for_continue(state.project_id, "podcast_publishing")
                    state = self._run_stage(state, stage_name, self.publish_agent)
                else:
                    state = self._run_stage(state, stage_name, self.agent_map[stage_name])
                    self._pause_if_review(state, stage_name)
                PodcastFullStateService.save(state)

            self._mark_done(state)
            PodcastFullStateService.save(state)
            return state

        except Exception:
            FormatTrackService.mark_failed(state.project_id, "podcast")
            raise

    def run(self, state: PodcastTrackState) -> PodcastTrackState:
        try:
            state = self._run_stage(state, "podcast_script", self.script_agent)
            PodcastFullStateService.save(state)
            self._pause_if_review(state, "podcast_script")

            state = self._run_stage(state, "podcast_voice_generation", self.voice_agent)
            PodcastFullStateService.save(state)
            self._pause_if_review(state, "podcast_voice_generation")

            state = self._run_stage(state, "podcast_audio_export", self.export_agent)
            PodcastFullStateService.save(state)
            self._pause_if_review(state, "podcast_audio_export")

            state = self._run_stage(state, "podcast_thumbnail_generation", self.thumbnail_agent)
            PodcastFullStateService.save(state)
            self._pause_if_review(state, "podcast_thumbnail_generation")

            state = self._run_stage(state, "podcast_seo_generation", self.seo_agent)
            PodcastFullStateService.save(state)
            self._pause_if_review(state, "podcast_seo_generation")

            if state.mode == "review":
                FormatTrackService.update(
                    project_id=state.project_id,
                    format="podcast",
                    status="awaiting_publish",
                    current_step="podcast_publishing",
                    progress=99,
                )
                PodcastFullStateService.save(state)
                ContinueFlagService.wait_for_continue(state.project_id, "podcast_publishing")

            state = self._run_stage(state, "podcast_publishing", self.publish_agent)
            self._mark_done(state)
            PodcastFullStateService.save(state)

            return state

        except Exception:
            FormatTrackService.mark_failed(state.project_id, "podcast")
            raise
