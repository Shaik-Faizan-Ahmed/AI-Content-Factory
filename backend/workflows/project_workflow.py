from dataclasses import asdict
from models.project_state import ProjectState
from models.blog_track_state import BlogTrackState
from models.social_track_state import SocialTrackState
from models.podcast_track_state import PodcastTrackState
from models.social_posts_track_state import SocialPostsTrackState
from agents.research_agent import ResearchAgent
from agents.cig_agent import CIGAgent
from services.project_status_service import ProjectStatusService
from services.project_full_state_service import ProjectFullStateService
from services.format_track_service import FormatTrackService
from services.continue_flag_service import ContinueFlagService
from services.stage_audit_service import StageAuditService


class ProjectWorkflow:
    """
    Runs the stage shared by every format track (research + Content Intent
    Graph) exactly once per project, on the project's own video-shaped
    ProjectState (it already models research/CIG status via the Project DB
    row from earlier phases). Once that shared stage completes, this fans
    out into one independent Celery task per requested format — each track
    runs its own pipeline from there and does not block on the others.
    """

    def __init__(self):
        self.research_agent = ResearchAgent()
        self.cig_agent = CIGAgent()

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

    def _run_shared_stage(self, state: ProjectState, stage_name: str, agent) -> ProjectState:
        audit = StageAuditService.start(state.project_id, "shared", stage_name)
        try:
            state = agent.run(state)
            state.last_error = None
            StageAuditService.finish(audit, "succeeded")
            return state
        except Exception as e:
            StageAuditService.finish(audit, "failed", str(e))
            error_message = str(e)
            print(f"[ProjectWorkflow] Shared stage '{stage_name}' failed: {error_message}")

            state.last_error = {"stage": stage_name, "message": error_message}
            ProjectStatusService.mark_stage_failed(state.project_id, stage_name, error_message)
            ProjectFullStateService.save(state)

            ContinueFlagService.wait_for_continue(state.project_id, stage_name)

            reloaded = ProjectFullStateService.load_as_state(state.project_id)
            if reloaded is not None:
                state = reloaded
            return state

    def run_shared_stage(self, state: ProjectState) -> ProjectState:
        state = self._run_shared_stage(state, "research", self.research_agent)
        ProjectFullStateService.save(state)
        self._pause_if_review(state, "research")

        state = self._run_shared_stage(state, "content_intent_graph", self.cig_agent)
        ProjectFullStateService.save(state)
        self._pause_if_review(state, "content_intent_graph")

        return state

    @staticmethod
    def build_blog_track_state(state: ProjectState) -> BlogTrackState:
        return BlogTrackState(
            project_id=state.project_id,
            topic=state.topic,
            language=state.language,
            mode=state.mode,
            defer_publishing=state.defer_publishing,
            user_id=state.user_id,
            ai_model=state.ai_model,
            blog_settings=state.blog_settings or {},
            brand_profile=state.brand_profile or {},
            research=state.research,
            sources=state.sources,
            content_intent_graph=state.content_intent_graph,
        )

    @staticmethod
    def build_social_track_state(state: ProjectState) -> SocialTrackState:
        """
        project_id is deliberately namespaced (not the real project's id) --
        see SocialTrackState's own docstring for why: it keeps the reused
        Video agents' storage paths and internal status calls from
        colliding with the real Video track running on the same project.
        parent_project_id carries the real id for everything this track's
        own workflow/routes need to look it up by.
        """
        social_profile = (state.brand_profile or {}).get("social", {})
        social_profile = social_profile if isinstance(social_profile, dict) else {}
        return SocialTrackState(
            project_id=f"{state.project_id}__social",
            parent_project_id=state.project_id,
            topic=state.topic,
            language=state.language,
            mode=state.mode,
            defer_publishing=state.defer_publishing,
            user_id=state.user_id,
            ai_model=state.ai_model,
            research=state.research,
            sources=state.sources,
            content_intent_graph=state.content_intent_graph,
            voice=state.voice,
            video_type=social_profile.get("script_type") or state.video_type,
            style=social_profile.get("visual_style") or state.style,
            image_source=state.image_source,
            brand_profile=state.brand_profile or {},
            # duration, aspect_ratio, caption_style, subtitles stay at
            # SocialTrackState's own forced defaults (30s, 9:16, centered).
        )

    @staticmethod
    def normalize_podcast_settings(ps: dict | None) -> dict:
        """
        Single source of truth for turning raw /generate/podcast settings
        into valid PodcastTrackState kwargs. Used both when a podcast is
        created with the project and when it is added to an existing one.
        """
        ps = ps or {}
        try:
            num_hosts = int(ps.get("num_hosts", 2))
        except (TypeError, ValueError):
            num_hosts = 2
        num_hosts = max(1, min(num_hosts, 3))

        # host_voices: list from settings, padded/trimmed to match num_hosts
        raw_voices = ps.get("host_voices") or []
        default_voices = ["narrator", "energetic", "male"]
        host_voices = [
            (raw_voices[i] if i < len(raw_voices) else default_voices[i % len(default_voices)])
            for i in range(num_hosts)
        ]
        return {
            "duration":           ps.get("duration", 300),
            "num_hosts":          num_hosts,
            "host_voices":        host_voices,
            "conversation_style": ps.get("conversation_style", "casual"),
            "custom_script":      ps.get("custom_script") or None,
            "include_brand_opening": bool(ps.get("include_brand_opening", True)),
            "include_brand_closing": bool(ps.get("include_brand_closing", True)),
        }

    @staticmethod
    def build_podcast_track_state(state: ProjectState) -> PodcastTrackState:
        settings = ProjectWorkflow.normalize_podcast_settings(state.podcast_settings)
        return PodcastTrackState(
            project_id=state.project_id,
            topic=state.topic,
            language=state.language,
            mode=state.mode,
            user_id=state.user_id,
            ai_model=state.ai_model,
            research=state.research,
            sources=state.sources,
            content_intent_graph=state.content_intent_graph,
            brand_profile=state.brand_profile or {},
            **settings,
        )

    @staticmethod
    def build_social_posts_track_state(state: ProjectState) -> SocialPostsTrackState:
        return SocialPostsTrackState(
            project_id=state.project_id, topic=state.topic, language=state.language,
            ai_model=state.ai_model, user_id=state.user_id, research=state.research,
            sources=state.sources, content_intent_graph=state.content_intent_graph,
            brand_profile=state.brand_profile or {}, settings=state.social_posts_settings or {},
        )

    def run(self, state: ProjectState, formats: list):
        """
        Runs the shared stage, then dispatches one Celery task per format.
        Imports the task module locally to avoid a circular import between
        workflows/ and tasks/ (tasks/pipeline_tasks.py imports this module).
        """
        from tasks.pipeline_tasks import run_video_track_task, run_blog_track_task, run_social_track_task, run_podcast_track_task, run_social_posts_track_task

        # Create all track rows immediately so the frontend workspace page
        # exits the "Setting up your project" screen as soon as the project
        # is created — before research even starts.
        for fmt in formats:
            if fmt != "video":  # video track is represented by the Project row itself
                FormatTrackService.create(state.project_id, fmt, user_id=state.user_id)

        try:
            state = self.run_shared_stage(state)
        except Exception:
            ProjectStatusService.mark_failed(state.project_id)
            raise

        if "video" in formats:
            run_video_track_task.delay(asdict(state))
        else:
            ProjectStatusService.update(
                project_id=state.project_id,
                status="tracks_running",
                current_step="tracks_running",
                progress=state.progress,
            )

        if "blog" in formats:
            blog_state = ProjectWorkflow.build_blog_track_state(state)
            run_blog_track_task.delay(asdict(blog_state))

        if "social" in formats:
            social_state = ProjectWorkflow.build_social_track_state(state)
            run_social_track_task.delay(asdict(social_state))

        if "podcast" in formats:
            podcast_state = ProjectWorkflow.build_podcast_track_state(state)
            run_podcast_track_task.delay(asdict(podcast_state))

        if "social_posts" in formats:
            social_posts_state = ProjectWorkflow.build_social_posts_track_state(state)
            run_social_posts_track_task.delay(asdict(social_posts_state))

        return state
