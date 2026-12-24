from dataclasses import asdict

from config.celery_app import celery_app
from models.project_state import ProjectState
from models.blog_track_state import BlogTrackState
from models.social_track_state import SocialTrackState
from models.podcast_track_state import PodcastTrackState
from models.social_posts_track_state import SocialPostsTrackState
from workflows.project_workflow import ProjectWorkflow
from workflows.content_workflow import ContentWorkflow
from workflows.blog_workflow import BlogWorkflow
from workflows.social_workflow import SocialWorkflow
from workflows.podcast_workflow import PodcastWorkflow
from services.project_full_state_service import ProjectFullStateService
from services.blog_full_state_service import BlogFullStateService
from services.podcast_full_state_service import PodcastFullStateService
from services.social_full_state_service import SocialFullStateService
from services.social_posts_full_state_service import SocialPostsFullStateService
from services.continue_flag_service import ContinueFlagService
from services.publication_scheduler_service import PublicationSchedulerService
from workflows.social_posts_workflow import SocialPostsWorkflow

VALID_STATE_FIELDS  = set(ProjectState.__dataclass_fields__.keys())
VALID_BLOG_FIELDS   = set(BlogTrackState.__dataclass_fields__.keys())
VALID_SOCIAL_FIELDS = set(SocialTrackState.__dataclass_fields__.keys())
VALID_PODCAST_FIELDS = set(PodcastTrackState.__dataclass_fields__.keys())
VALID_SOCIAL_POSTS_FIELDS = set(SocialPostsTrackState.__dataclass_fields__.keys())


def _state_from_dict(data: dict) -> ProjectState:
    filtered = {k: v for k, v in data.items() if k in VALID_STATE_FIELDS}
    return ProjectState(**filtered)


def _blog_state_from_dict(data: dict) -> BlogTrackState:
    filtered = {k: v for k, v in data.items() if k in VALID_BLOG_FIELDS}
    return BlogTrackState(**filtered)


def _social_state_from_dict(data: dict) -> SocialTrackState:
    filtered = {k: v for k, v in data.items() if k in VALID_SOCIAL_FIELDS}
    return SocialTrackState(**filtered)


def _podcast_state_from_dict(data: dict) -> PodcastTrackState:
    filtered = {k: v for k, v in data.items() if k in VALID_PODCAST_FIELDS}
    return PodcastTrackState(**filtered)


def _social_posts_state_from_dict(data: dict) -> SocialPostsTrackState:
    filtered = {k: v for k, v in data.items() if k in VALID_SOCIAL_POSTS_FIELDS}
    return SocialPostsTrackState(**filtered)


@celery_app.task(name="pipeline.run_project", bind=True, max_retries=0)
def run_project_task(self, state_dict: dict, formats: list):
    """
    Entry point for a newly created project. Runs the shared research + CIG
    stage once, then fans out into one task per requested format track.
    """
    state = _state_from_dict(state_dict)
    workflow = ProjectWorkflow()
    result_state = workflow.run(state, formats)
    return asdict(result_state)


@celery_app.task(name="pipeline.run_video_track", bind=True, max_retries=0)
def run_video_track_task(self, state_dict: dict):
    state = _state_from_dict(state_dict)
    workflow = ContentWorkflow()
    result_state = workflow.run(state)
    return asdict(result_state)


@celery_app.task(name="pipeline.run_blog_track", bind=True, max_retries=0)
def run_blog_track_task(self, state_dict: dict):
    state = _blog_state_from_dict(state_dict)
    workflow = BlogWorkflow()
    result_state = workflow.run(state)
    return asdict(result_state)


@celery_app.task(name="pipeline.run_social_track", bind=True, max_retries=0)
def run_social_track_task(self, state_dict: dict):
    state = _social_state_from_dict(state_dict)
    workflow = SocialWorkflow()
    result_state = workflow.run(state)
    return asdict(result_state)


@celery_app.task(name="pipeline.run", bind=True, max_retries=0)
def run_pipeline_task(self, state_dict: dict):
    """
    Deprecated single-format entry point, kept only so nothing importing it
    directly breaks. New project creation goes through run_project_task.
    """
    state = _state_from_dict(state_dict)
    workflow = ContentWorkflow()
    result_state = workflow.run(state)
    return asdict(result_state)


@celery_app.task(name="pipeline.regenerate_stage", bind=True, max_retries=0)
def regenerate_stage_task(self, state_dict: dict, stage: str):
    state = _state_from_dict(state_dict)
    workflow = ContentWorkflow()
    try:
        state = workflow.run_single_stage(state, stage)
        ProjectFullStateService.save(state)
        ContinueFlagService.set_flag(state.project_id, stage)
        return {"status": "ok", "stage": stage}
    except Exception as e:
        return {"status": "error", "stage": stage, "message": str(e)}


@celery_app.task(name="pipeline.regenerate_blog_stage", bind=True, max_retries=0)
def regenerate_blog_stage_task(self, state_dict: dict, stage: str):
    state = _blog_state_from_dict(state_dict)
    workflow = BlogWorkflow()
    try:
        # Run from the failed stage through to the end of the pipeline.
        # run_single_stage + set_flag is wrong here because the workflow
        # thread already exited on failure — there is nobody waiting on
        # that flag. run_from_stage restarts the pipeline from this point.
        state = workflow.run_from_stage(state, stage)
        return {"status": "ok", "stage": stage}
    except Exception as e:
        return {"status": "error", "stage": stage, "message": str(e)}


@celery_app.task(name="pipeline.regenerate_social_stage", bind=True, max_retries=0)
def regenerate_social_stage_task(self, state_dict: dict, stage: str):
    state = _social_state_from_dict(state_dict)
    workflow = SocialWorkflow()
    try:
        state = workflow.run_from_stage(state, stage)
        return {"status": "ok", "stage": stage}
    except Exception as e:
        return {"status": "error", "stage": stage, "message": str(e)}


@celery_app.task(name="pipeline.run_podcast_track", bind=True, max_retries=0)
def run_podcast_track_task(self, state_dict: dict):
    state = _podcast_state_from_dict(state_dict)
    workflow = PodcastWorkflow()
    result_state = workflow.run(state)
    return asdict(result_state)


@celery_app.task(name="pipeline.run_social_posts_track", bind=True, max_retries=0)
def run_social_posts_track_task(self, state_dict: dict):
    state = _social_posts_state_from_dict(state_dict)
    return asdict(SocialPostsWorkflow().run(state))


@celery_app.task(name="pipeline.regenerate_social_posts", bind=True, max_retries=0)
def regenerate_social_posts_task(self, state_dict: dict, stage: str = "social_posts_content"):
    state = _social_posts_state_from_dict(state_dict)
    workflow = SocialPostsWorkflow()
    if stage == "social_posts_visuals":
        return asdict(workflow.render_visuals(state))
    state.posts = []
    return asdict(workflow.run(state))


@celery_app.task(name="pipeline.regenerate_podcast_stage", bind=True, max_retries=0)
def regenerate_podcast_stage_task(self, state_dict: dict, stage: str):
    state = _podcast_state_from_dict(state_dict)
    workflow = PodcastWorkflow()
    try:
        state = workflow.run_from_stage(state, stage)
        return {"status": "ok", "stage": stage}
    except Exception as e:
        return {"status": "error", "stage": stage, "message": str(e)}


@celery_app.task(name="pipeline.schedule_publication", bind=True, max_retries=0)
def schedule_publication_task(self, publication_id: str):
    PublicationSchedulerService.execute(publication_id)
    return {"status": "processed", "publication_id": publication_id}
