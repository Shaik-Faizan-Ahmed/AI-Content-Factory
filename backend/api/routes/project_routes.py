import json
import io
import shutil
import asyncio
import zipfile
from datetime import datetime, timezone, timedelta
from dataclasses import asdict
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import List
from api.schemas.project_schema import CreateProjectRequest
from api.dependencies import get_current_user, get_current_user_sse
from services.project_registry_service import ProjectRegistryService
from services.project_asset_service import ProjectAssetService
from services.project_full_state_service import ProjectFullStateService
from services.continue_flag_service import ContinueFlagService
from services.workflow_runner_service import WorkflowRunnerService
from services.publish_service import PublishService
from services.blog_publish_service import BlogPublishService
from services.format_track_service import FormatTrackService
from services.project_status_service import ProjectStatusService
from workflows.project_workflow import ProjectWorkflow
from services.blog_full_state_service import BlogFullStateService
from services.blog_compiler_service import BlogCompilerService
from services.blog_images_service import BlogImagesService
from services.social_full_state_service import SocialFullStateService
from services.podcast_full_state_service import PodcastFullStateService
from services.podcast_publish_service import PodcastPublishService
from models.project_state import ProjectState
from models.blog_track_state import BlogTrackState
from models.social_track_state import SocialTrackState
from models.podcast_track_state import PodcastTrackState
from models.social_posts_track_state import SocialPostsTrackState
from services.social_posts_full_state_service import SocialPostsFullStateService
from services.social_posts_compiler_service import SocialPostsCompilerService
from models.db_models import User
from tasks.pipeline_tasks import regenerate_stage_task, regenerate_blog_stage_task, regenerate_social_stage_task, regenerate_podcast_stage_task, schedule_publication_task
from services.publication_record_service import PublicationRecordService
from services.publication_scheduler_service import PublicationSchedulerService
from pathlib import Path

router = APIRouter()

BASE_URL = "http://localhost:8000"
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BACKEND_DIR / "storage"


@router.get("/blog/images/search")
def search_blog_cover_images(
    query: str = Query(min_length=2, max_length=200),
    current_user: User = Depends(get_current_user),
):
    try:
        return {"results": BlogImagesService.search_images(query)}
    except Exception as e:
        print(f"[BlogImageSearch] Search failed: {e}")
        raise HTTPException(status_code=502, detail="Image search failed. Check the image-search service configuration and try again.")

VALID_STATE_FIELDS = set(ProjectState.__dataclass_fields__.keys())


def build_state(data: dict) -> ProjectState:
    filtered = {k: v for k, v in data.items() if k in VALID_STATE_FIELDS}
    return ProjectState(**filtered)


def to_url(path: str) -> str:
    if not path:
        return ""
    p = Path(path)
    # Older states store paths relative to the backend working directory.
    # Resolve them against BACKEND_DIR explicitly instead of the API process cwd.
    if not p.is_absolute():
        p = BACKEND_DIR / p
    p = p.resolve()
    try:
        rel = p.relative_to(STORAGE_DIR)
        return f"{BASE_URL}/storage/{rel.as_posix()}"
    except Exception:
        return path


def get_thumbnail_url_from_state(project_id: str) -> str:
    state_path = STORAGE_DIR / "projects" / project_id / "state.json"
    if not state_path.exists():
        return ""
    try:
        with open(state_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        paths = data.get("thumbnail_paths", [])
        if paths:
            return to_url(paths[0])
    except Exception:
        pass
    return ""


class ContinueRequest(BaseModel):
    stage: str
    platforms: list = ["youtube"]


class RegenerateRequest(BaseModel):
    stage: str


class RepublishRequest(BaseModel):
    platforms: List[str] = ["youtube"]


class SchedulePublicationRequest(BaseModel):
    project_id: str
    format: str
    scheduled_at: datetime
    timezone: str = "UTC"


class ReschedulePublicationRequest(BaseModel):
    scheduled_at: datetime
    timezone: str = "UTC"


@router.post("/projects")
def create_project(
    request: CreateProjectRequest,
    current_user: User = Depends(get_current_user),
):
    formats = request.formats or ["video"]
    state = ProjectState(
        topic=request.topic,
        video_type=request.video_type,
        duration=request.duration,
        voice=request.voice,
        style=request.style,
        language=request.language,
        mode=request.mode,
        custom_script=request.custom_script,
        ai_model=request.ai_model,
        image_source=request.image_source,
        subtitles=request.subtitles,
        aspect_ratio=request.aspect_ratio,
        user_id=current_user.id,
        podcast_settings=request.podcast_settings,
        blog_settings=request.blog_settings,
        brand_profile=request.brand_profile or {},
        include_brand_opening=request.include_brand_opening,
        include_brand_closing=request.include_brand_closing,
        defer_publishing=request.defer_publishing,
        social_posts_settings=request.social_posts_settings,
    )
    if "blog" in formats and state.blog_settings:
        try:
            state.blog_settings = BlogImagesService.prepare_uploaded_cover(state.project_id, state.blog_settings)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
    ProjectRegistryService.register_project(
        project_id=state.project_id,
        topic=state.topic,
        status="queued",
        video_type=state.video_type,
        duration=state.duration,
        user_id=current_user.id,
        formats=formats,
    )
    WorkflowRunnerService.start(state, formats)
    return {"project_id": state.project_id, "status": "queued", "formats": formats}


@router.get("/projects")
def get_projects(current_user: User = Depends(get_current_user)):
    projects = ProjectRegistryService.get_all_projects(user_id=current_user.id)
    for p in projects:
        # Self-heal non-video projects (e.g. podcast-only): their Project row
        # is only ever written by the video pipeline, so it can be left in any
        # stale state, not just 'tracks_running'. Derive it from the tracks.
        if "video" not in (p.get("formats") or ["video"]):
            synced = ProjectStatusService.sync_from_tracks(p["project_id"])
            if synced:
                p.update(synced)
        if not p.get("thumbnail_url"):
            thumb = get_thumbnail_url_from_state(p["project_id"])
            if thumb:
                p["thumbnail_url"] = thumb
                ProjectRegistryService.update_project(p["project_id"], {"thumbnail_url": thumb})
        # Include lightweight per-format status so dashboard consumers can
        # surface a failed or review-ready secondary track independently of
        # the parent project's (video or rolled-up) status.
        p["track_summaries"] = [
            {
                "format": track.get("format"),
                "status": track.get("status"),
                "current_step": track.get("current_step"),
                "progress": track.get("progress"),
            }
            for track in FormatTrackService.get_all(p["project_id"])
        ]
    return projects


@router.get("/projects/{project_id}")
def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    state = ProjectFullStateService.load(project_id) or {}
    project["research_warnings"] = state.get("research_warnings", [])
    project["grounding_status"] = (state.get("content_intent_graph") or {}).get("grounding_status", "pending")
    return project


@router.get("/projects/{project_id}/state")
def get_project_state(
    project_id: str,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    state = ProjectFullStateService.load(project_id)
    if not state:
        return project

    state["audio_url"]      = to_url(state.get("audio_path", ""))
    state["video_url"]      = to_url(state.get("video_path", ""))
    state["subtitle_url"]   = to_url(state.get("subtitle_path", ""))
    state["image_urls"]     = [
        {**img, "url": to_url(img.get("image_path", ""))}
        for img in state.get("image_paths", [])
    ]
    state["thumbnail_urls"] = [to_url(p) for p in state.get("thumbnail_paths", [])]
    first_thumb = next((to_url(p) for p in state.get("thumbnail_paths", []) if p), "")
    state["thumbnail_url"]  = first_thumb
    return state


@router.post("/projects/{project_id}/continue")
def continue_project(
    project_id: str,
    body: ContinueRequest,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if body.stage == "publishing":
        state_data = ProjectFullStateService.load(project_id)
        if state_data:
            state_data["publish_platforms"] = body.platforms
            state_data["user_id"] = current_user.id
            project_dir = STORAGE_DIR / "projects" / project_id
            with open(project_dir / "state.json", "w", encoding="utf-8") as f:
                json.dump(state_data, f, indent=2, ensure_ascii=False)
    ContinueFlagService.set_flag(project_id, body.stage)
    return {"status": "ok", "stage": body.stage}


@router.post("/projects/{project_id}/republish")
def republish_project(
    project_id: str,
    body: RepublishRequest,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    state_data = ProjectFullStateService.load(project_id)
    if not state_data:
        raise HTTPException(status_code=404, detail="Project state not found")

    state = build_state(state_data)
    state.user_id = current_user.id
    state.publish_platforms = body.platforms

    try:
        publish_data = PublishService.publish(state)
        state.publish_data = publish_data
        ProjectFullStateService.save(state)
        return publish_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/projects/{project_id}/regenerate")
def regenerate_stage(
    project_id: str,
    body: RegenerateRequest,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    state_data = ProjectFullStateService.load(project_id)
    if not state_data:
        raise HTTPException(status_code=404, detail="State not found")

    valid_stages = {
        "script", "scene_planning",
        "image_generation", "voice_generation", "video_review",
        "thumbnail_generation", "seo_generation",
    }
    if body.stage not in valid_stages:
        raise HTTPException(status_code=400, detail=f"Unknown stage: {body.stage}")

    state = build_state(state_data)
    regenerate_stage_task.delay(asdict(state), body.stage)
    return {"status": "regenerating", "stage": body.stage}


@router.post("/projects/{project_id}/tracks/{format}/republish")
def republish_track(
    project_id: str,
    format: str,
    current_user: User = Depends(get_current_user),
):
    """
    On-demand republish for a single track, used by Page 2's "Re-publish"
    button. Mirrors /projects/{id}/republish but scoped to one format —
    currently only blog/WordPress needs this, since video's republish
    already lives at the route above.
    """
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if format == "blog":
        state_data = BlogFullStateService.load(project_id)
        if not state_data:
            raise HTTPException(status_code=404, detail="Blog state not found")
        state = build_blog_state(state_data)
        state.user_id = current_user.id
        try:
            publish_data = BlogPublishService.publish(state)
            state.publish_data = publish_data
            BlogFullStateService.save(state)
            return publish_data
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    if format == "social":
        state_data = SocialFullStateService.load(project_id)
        if not state_data:
            raise HTTPException(status_code=404, detail="Social state not found")
        state = build_social_state(state_data)
        state.user_id = current_user.id
        try:
            publish_data = PublishService.publish(state)
            state.publish_data = publish_data
            SocialFullStateService.save(state)
            return publish_data
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    if format == "podcast":
        state_data = PodcastFullStateService.load(project_id)
        if not state_data:
            raise HTTPException(status_code=404, detail="Podcast state not found")
        state = build_podcast_state(state_data)
        state.user_id = current_user.id
        try:
            publish_data = PodcastPublishService.publish(state)
            state.publish_data = publish_data
            PodcastFullStateService.save(state)
            if publish_data.get("platforms"):
                FormatTrackService.mark_published(project_id, "podcast")
            return publish_data
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    raise HTTPException(status_code=400, detail=f"Use /projects/{project_id}/republish for the video track")


class AddFormatRequest(BaseModel):
    format: str
    # Video-specific fields — ignored for blog/social, used only when
    # format == "video". Mirrors CreateProjectRequest's defaults so a
    # video added post-hoc behaves the same as one created fresh.
    duration: int = 60
    voice: str = "narrator"
    style: str = "documentary"
    subtitles: bool = True
    image_source: str = "ai"
    aspect_ratio: str = "16:9"
    custom_script: str | None = None
    video_type: str = "educational"
    # Podcast-specific settings — used only when format == "podcast".
    # Same shape as CreateProjectRequest.podcast_settings:
    # {num_hosts, host_voices, duration, conversation_style, custom_script}
    podcast_settings: dict | None = None
    blog_settings: dict | None = None
    social_posts_settings: dict | None = None
    brand_profile: dict | None = None
    include_brand_opening: bool = True
    include_brand_closing: bool = True
    defer_publishing: bool = False


class TrackContinueRequest(BaseModel):
    stage: str


class TrackRegenerateRequest(BaseModel):
    stage: str


class SaveSocialPostsRequest(BaseModel):
    posts: list[dict]


VALID_BLOG_FIELDS = set(BlogTrackState.__dataclass_fields__.keys())
VALID_SOCIAL_FIELDS = set(SocialTrackState.__dataclass_fields__.keys())
VALID_PODCAST_FIELDS = set(PodcastTrackState.__dataclass_fields__.keys())
VALID_SOCIAL_POSTS_FIELDS = set(SocialPostsTrackState.__dataclass_fields__.keys())


def build_blog_state(data: dict) -> BlogTrackState:
    filtered = {k: v for k, v in data.items() if k in VALID_BLOG_FIELDS}
    return BlogTrackState(**filtered)


def build_social_state(data: dict) -> SocialTrackState:
    filtered = {k: v for k, v in data.items() if k in VALID_SOCIAL_FIELDS}
    return SocialTrackState(**filtered)


def build_podcast_state(data: dict) -> PodcastTrackState:
    filtered = {k: v for k, v in data.items() if k in VALID_PODCAST_FIELDS}
    return PodcastTrackState(**filtered)


def build_social_posts_state(data: dict) -> SocialPostsTrackState:
    filtered = {k: v for k, v in data.items() if k in VALID_SOCIAL_POSTS_FIELDS}
    return SocialPostsTrackState(**filtered)


@router.get("/projects/{project_id}/tracks")
def get_project_tracks(
    project_id: str,
    current_user: User = Depends(get_current_user),
):
    """
    Lists every format track on a project. Video isn't a FormatTrack row
    (it predates the multi-track model and still lives on the Project row
    itself), so it's synthesized here alongside whatever other tracks exist.
    """
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    now = datetime.now(timezone.utc)
    # Backfill project JSON for already-confirmed scheduled publications.
    # Older Calendar refreshes updated only the database row, so the project
    # details page could otherwise miss a link for something already public.
    for record_id in PublicationRecordService.published_for_project(current_user.id, project_id):
        record = PublicationRecordService.get(record_id)
        if record:
            try:
                published_at = record.published_at or record.scheduled_at or now.replace(tzinfo=None)
                PublicationSchedulerService._sync_project_published(record, published_at)
            except Exception as exc:
                print(f"[ProjectTracks] Published link sync failed for {record_id}: {exc}")

    for record_id in PublicationRecordService.due_for_refresh(
        current_user.id, before=now, checked_before=now - timedelta(minutes=2), project_id=project_id,
    ):
        try:
            PublicationSchedulerService.refresh(record_id)
        except Exception as exc:
            print(f"[ProjectTracks] Scheduled publication refresh failed for {record_id}: {exc}")

    tracks = []
    if "video" in (project.get("formats") or ["video"]):
        tracks.append({
            "format":       "video",
            "status":       project.get("status"),
            "current_step": project.get("current_step"),
            "progress":     project.get("progress"),
        })
    tracks.extend(FormatTrackService.get_all(project_id))
    return {"project_id": project_id, "tracks": tracks}


@router.post("/projects/{project_id}/tracks")
def add_format_track(
    project_id: str,
    body: AddFormatRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Add a new format track to an already-existing project.
    Reuses research + CIG that already ran — does NOT re-run them.
    """
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    fmt = body.format.lower()
    if fmt not in {"blog", "social", "social_posts", "video", "podcast"}:
        raise HTTPException(status_code=400, detail=f"Adding '{fmt}' is not supported yet. Supported: blog, social, social_posts, video, podcast")

    existing_formats = project.get("formats") or ["video"]
    if fmt in existing_formats:
        raise HTTPException(status_code=409, detail=f"This project already has a '{fmt}' track.")

    state_data = ProjectFullStateService.load(project_id)
    if not state_data:
        raise HTTPException(status_code=404, detail="Project state not found.")
    if not state_data.get("research"):
        raise HTTPException(status_code=400, detail="Research has not completed yet — wait for the project to finish before adding a format.")

    blog_settings = body.blog_settings or {}
    if fmt == "blog":
        try:
            blog_settings = BlogImagesService.prepare_uploaded_cover(project_id, blog_settings)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    # Create FormatTrack row immediately so the workspace sees it.
    # Video is the one exception — it isn't a FormatTrack row; it lives on
    # the Project row itself (predates the multi-track model), and
    # get_project_tracks() already synthesizes it from `formats` + the
    # Project row's own status/current_step/progress.
    if fmt != "video":
        FormatTrackService.create(project_id, fmt)

    # Update formats list on the Project row
    updated_formats = existing_formats + [fmt]
    ProjectRegistryService.update_project(project_id, {"formats": json.dumps(updated_formats)})

    # Build the track state seeded with existing research — skip re-running
    # the shared research + CIG stage, which already ran for this project.
    if fmt == "blog":
        from tasks.pipeline_tasks import run_blog_track_task
        blog_state = BlogTrackState(
            project_id=project_id,
            topic=state_data.get("topic", ""),
            language=state_data.get("language", "english"),
            mode=state_data.get("mode", "review"),
            defer_publishing=body.defer_publishing,
            user_id=current_user.id,
            ai_model=state_data.get("ai_model", "cloud_ai"),
            blog_settings=blog_settings,
            brand_profile=body.brand_profile or state_data.get("brand_profile", {}),
            research=state_data.get("research", ""),
            sources=state_data.get("sources", []),
            content_intent_graph=state_data.get("content_intent_graph", {}),
        )
        run_blog_track_task.delay(asdict(blog_state))
    elif fmt == "social":
        from tasks.pipeline_tasks import run_social_track_task
        social_profile = (body.brand_profile or state_data.get("brand_profile", {})).get("social", {})
        social_profile = social_profile if isinstance(social_profile, dict) else {}
        social_state = SocialTrackState(
            project_id=f"{project_id}__social",
            parent_project_id=project_id,
            topic=state_data.get("topic", ""),
            language=state_data.get("language", "english"),
            mode=state_data.get("mode", "review"),
            defer_publishing=body.defer_publishing,
            user_id=current_user.id,
            ai_model=state_data.get("ai_model", "cloud_ai"),
            research=state_data.get("research", ""),
            sources=state_data.get("sources", []),
            content_intent_graph=state_data.get("content_intent_graph", {}),
            voice=state_data.get("voice", "narrator"),
            video_type=social_profile.get("script_type") or state_data.get("video_type", "educational"),
            style=social_profile.get("visual_style") or state_data.get("style", "documentary"),
            image_source=state_data.get("image_source", "ai"),
            brand_profile=body.brand_profile or state_data.get("brand_profile", {}),
        )
        run_social_track_task.delay(asdict(social_state))
    elif fmt == "video":
        from tasks.pipeline_tasks import run_video_track_task
        video_state = ProjectState(
            project_id=project_id,
            topic=state_data.get("topic", ""),
            language=state_data.get("language", "english"),
            mode=state_data.get("mode", "review"),
            user_id=current_user.id,
            ai_model=state_data.get("ai_model", "cloud_ai"),
            research=state_data.get("research", ""),
            sources=state_data.get("sources", []),
            content_intent_graph=state_data.get("content_intent_graph", {}),
            # New-to-video fields, not frozen — collected via /generate/video
            video_type=body.video_type,
            duration=body.duration,
            voice=body.voice,
            style=body.style,
            subtitles=body.subtitles,
            image_source=body.image_source,
            aspect_ratio=body.aspect_ratio,
            custom_script=body.custom_script,
            brand_profile=body.brand_profile or state_data.get("brand_profile", {}),
            include_brand_opening=body.include_brand_opening,
            include_brand_closing=body.include_brand_closing,
            defer_publishing=body.defer_publishing,
        )
        # Video's status lives on the Project row, which still has whatever
        # status an earlier format track left it at (e.g. "completed" from
        # blog finishing first) — reset it so the workspace shows this new
        # video track as freshly queued instead of stale/misleading.
        ProjectStatusService.update(project_id, status="queued", current_step="queued", progress=0)
        run_video_track_task.delay(asdict(video_state))
    elif fmt == "podcast":
        from tasks.pipeline_tasks import run_podcast_track_task
        podcast_state = PodcastTrackState(
            project_id=project_id,
            topic=state_data.get("topic", ""),
            language=state_data.get("language", "english"),
            mode=state_data.get("mode", "review"),
            user_id=current_user.id,
            ai_model=state_data.get("ai_model", "cloud_ai"),
            research=state_data.get("research", ""),
            sources=state_data.get("sources", []),
            content_intent_graph=state_data.get("content_intent_graph", {}),
            brand_profile=body.brand_profile or state_data.get("brand_profile", {}),
            # New-to-podcast fields, not frozen — collected via /generate/podcast
            **ProjectWorkflow.normalize_podcast_settings(body.podcast_settings),
        )
        run_podcast_track_task.delay(asdict(podcast_state))
    elif fmt == "social_posts":
        from tasks.pipeline_tasks import run_social_posts_track_task
        social_posts_state = SocialPostsTrackState(
            project_id=project_id, topic=state_data.get("topic", ""),
            language=state_data.get("language", "english"), user_id=current_user.id,
            ai_model=state_data.get("ai_model", "cloud_ai"),
            research=state_data.get("research", ""), sources=state_data.get("sources", []),
            content_intent_graph=state_data.get("content_intent_graph", {}),
            brand_profile=body.brand_profile or state_data.get("brand_profile", {}),
            settings=body.social_posts_settings or {},
        )
        run_social_posts_track_task.delay(asdict(social_posts_state))

    return {
        "status": "queued",
        "project_id": project_id,
        "format": fmt,
        "formats": updated_formats,
    }


@router.get("/projects/{project_id}/tracks/{format}/state")
def get_track_state(
    project_id: str,
    format: str,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if format == "video":
        return get_project_state(project_id, current_user)

    if format == "blog":
        state = BlogFullStateService.load(project_id)
        if not state:
            track = FormatTrackService.get(project_id, "blog")
            return track or {"format": "blog", "status": "queued"}
        if isinstance(state.get("blog_content"), dict):
            state["blog_content"]["body"] = BlogCompilerService.recover_markdown_body(state["blog_content"])
        state["cover_image_url"] = to_url(state.get("cover_image_path", ""))
        return state

    if format == "social":
        state = SocialFullStateService.load(project_id)
        if not state:
            track = FormatTrackService.get(project_id, "social")
            return track or {"format": "social", "status": "queued"}
        state["video_url"] = to_url(state.get("video_path", ""))
        state["audio_url"] = to_url(state.get("audio_path", ""))
        state["thumbnail_urls"] = [to_url(p) for p in state.get("thumbnail_paths", [])]
        state["thumbnail_url"] = next((u for u in state["thumbnail_urls"] if u), "")
        return state

    if format == "podcast":
        state = PodcastFullStateService.load(project_id)
        if not state:
            track = FormatTrackService.get(project_id, "podcast")
            return track or {"format": "podcast", "status": "queued"}
        state["audio_url"] = to_url(state.get("audio_path", ""))
        state["audio_wav_url"] = to_url(state.get("audio_wav_path", ""))
        return state

    if format == "social_posts":
        state = SocialPostsFullStateService.load(project_id)
        if not state:
            track = FormatTrackService.get(project_id, "social_posts")
            return track or {"format": "social_posts", "status": "queued"}
        changed = False
        for post in state.get("posts", []):
            if not isinstance(post, dict):
                continue
            for field in ("title", "caption"):
                cleaned = SocialPostsCompilerService._clean_visible_text(post.get(field, ""))
                if cleaned != post.get(field, ""):
                    post[field] = cleaned
                    changed = True
            for field in ("hashtags", "thread_posts"):
                values = post.get(field, [])
                if isinstance(values, list):
                    cleaned_values = [SocialPostsCompilerService._clean_visible_text(x) for x in values]
                    if cleaned_values != values:
                        post[field] = cleaned_values
                        changed = True
            for slide in post.get("slides", []):
                if not isinstance(slide, dict):
                    continue
                for field in ("heading", "body"):
                    cleaned = SocialPostsCompilerService._clean_visible_text(slide.get(field, ""))
                    if cleaned != slide.get(field, ""):
                        slide[field] = cleaned
                        changed = True
        if changed:
            SocialPostsFullStateService.save(build_social_posts_state(state))
        for post in state.get("posts", []):
            if not isinstance(post, dict):
                continue
            if post.get("image_path"):
                post["image_url"] = to_url(post["image_path"])
            for slide in post.get("slides", []):
                if isinstance(slide, dict) and slide.get("image_path"):
                    slide["image_url"] = to_url(slide["image_path"])
        return state

    raise HTTPException(status_code=400, detail=f"Unknown format: {format}")


@router.put("/projects/{project_id}/tracks/social_posts/state")
def save_social_posts_state(
    project_id: str,
    body: SaveSocialPostsRequest,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project or "social_posts" not in (project.get("formats") or []):
        raise HTTPException(status_code=404, detail="Social Posts track not found")
    if len(body.posts) > 25:
        raise HTTPException(status_code=400, detail="A project can save up to 25 social drafts at a time.")
    state = SocialPostsFullStateService.load_as_state(project_id)
    if state is None:
        raise HTTPException(status_code=409, detail="Social post drafts are not ready yet.")
    state.posts = body.posts
    SocialPostsFullStateService.save(state)
    return {"status": "saved", "posts": state.posts}


@router.get("/projects/{project_id}/tracks/social_posts/download")
def download_social_posts_assets(
    project_id: str,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    state = SocialPostsFullStateService.load(project_id)
    if not state:
        raise HTTPException(status_code=404, detail="Social Posts output is not ready")
    root = (STORAGE_DIR / "projects" / project_id).resolve()
    buffer = io.BytesIO()
    seen = set()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for post_index, post in enumerate(state.get("posts", []), start=1):
            if not isinstance(post, dict):
                continue
            paths = [(post.get("image_path"), "post.png")]
            paths.extend((slide.get("image_path"), f"slide-{slide_index:02d}.png")
                         for slide_index, slide in enumerate(post.get("slides", []), start=1)
                         if isinstance(slide, dict))
            for raw_path, filename in paths:
                if not raw_path:
                    continue
                path = Path(raw_path)
                if not path.is_absolute():
                    path = BACKEND_DIR / path
                path = path.resolve()
                try:
                    path.relative_to(root)
                except ValueError:
                    continue
                if path.is_file() and path not in seen:
                    seen.add(path)
                    safe_platform = str(post.get("platform", "social")).replace("/", "-")
                    archive.write(path, f"{post_index:02d}-{safe_platform}/{filename}")
    if not seen:
        raise HTTPException(status_code=404, detail="No visual assets are available for this Social Posts track")
    return StreamingResponse(
        io.BytesIO(buffer.getvalue()),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="social-post-assets-{project_id[:8]}.zip"'},
    )


@router.get("/projects/{project_id}/tracks/podcast/download")
def download_podcast(
    project_id: str,
    current_user: User = Depends(get_current_user),
):
    """Return the generated podcast MP3 as a file attachment."""
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    state = PodcastFullStateService.load(project_id)
    if not state:
        raise HTTPException(status_code=404, detail="Podcast state not found")

    audio_path = state.get("audio_path") or state.get("mp3_path")
    if not audio_path:
        raise HTTPException(status_code=404, detail="Podcast MP3 is not available")

    path = Path(audio_path)
    if not path.is_absolute():
        path = BACKEND_DIR / path
    path = path.resolve()
    try:
        path.relative_to(STORAGE_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=404, detail="Podcast MP3 is not available")
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Podcast MP3 is not available")

    return FileResponse(
        path,
        media_type="audio/mpeg",
        filename="podcast.mp3",
    )


@router.post("/projects/{project_id}/tracks/{format}/continue")
def continue_track(
    project_id: str,
    format: str,
    body: TrackContinueRequest,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if format == "video":
        ContinueFlagService.set_flag(project_id, body.stage)
        return {"status": "ok", "format": format, "stage": body.stage}

    if format == "blog":
        ContinueFlagService.set_flag(project_id, body.stage)
        return {"status": "ok", "format": format, "stage": body.stage}

    if format == "social":
        ContinueFlagService.set_flag(project_id, body.stage)
        return {"status": "ok", "format": format, "stage": body.stage}

    if format == "podcast":
        ContinueFlagService.set_flag(project_id, body.stage)
        return {"status": "ok", "format": format, "stage": body.stage}

    if format == "social_posts":
        raise HTTPException(status_code=400, detail="Social post drafts do not require a publishing continuation.")

    raise HTTPException(status_code=400, detail=f"Unknown format: {format}")


@router.post("/projects/{project_id}/tracks/{format}/regenerate")
def regenerate_track_stage(
    project_id: str,
    format: str,
    body: TrackRegenerateRequest,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if format == "blog":
        state_data = BlogFullStateService.load(project_id)
        if not state_data:
            raise HTTPException(status_code=404, detail="Blog state not found")
        if body.stage not in {"blog_content", "blog_seo", "blog_images", "blog_publishing"}:
            raise HTTPException(status_code=400, detail=f"Unknown blog stage: {body.stage}")
        state = build_blog_state(state_data)
        regenerate_blog_stage_task.delay(asdict(state), body.stage)
        return {"status": "regenerating", "format": format, "stage": body.stage}

    if format == "social":
        state_data = SocialFullStateService.load(project_id)
        if not state_data:
            raise HTTPException(status_code=404, detail="Social state not found")
        valid_social_stages = {
            "social_script", "social_scene_planning", "social_image_generation",
            "social_voice_generation", "social_video_assembly",
            "social_thumbnail_generation", "social_seo_generation", "social_publishing",
        }
        if body.stage not in valid_social_stages:
            raise HTTPException(status_code=400, detail=f"Unknown social stage: {body.stage}")
        state = build_social_state(state_data)
        regenerate_social_stage_task.delay(asdict(state), body.stage)
        return {"status": "regenerating", "format": format, "stage": body.stage}

    if format == "podcast":
        state_data = PodcastFullStateService.load(project_id)
        if not state_data:
            raise HTTPException(status_code=404, detail="Podcast state not found")
        valid_podcast_stages = {
            "podcast_script", "podcast_voice_generation", "podcast_audio_export",
            "podcast_thumbnail_generation", "podcast_seo_generation", "podcast_publishing",
        }
        if body.stage not in valid_podcast_stages:
            raise HTTPException(status_code=400, detail=f"Unknown podcast stage: {body.stage}")
        state = build_podcast_state(state_data)
        regenerate_podcast_stage_task.delay(asdict(state), body.stage)
        return {"status": "regenerating", "format": format, "stage": body.stage}

    if format == "social_posts":
        state_data = SocialPostsFullStateService.load(project_id)
        if not state_data:
            raise HTTPException(status_code=404, detail="Social Posts state not found")
        if body.stage not in {"social_posts_content", "social_posts_visuals"}:
            raise HTTPException(status_code=400, detail=f"Unknown Social Posts stage: {body.stage}")
        if body.stage == "social_posts_visuals":
            FormatTrackService.update(project_id, "social_posts", "designing_visuals", body.stage, 70)
        from tasks.pipeline_tasks import regenerate_social_posts_task
        regenerate_social_posts_task.delay(asdict(build_social_posts_state(state_data)), body.stage)
        return {"status": "regenerating", "format": format, "stage": body.stage}

    raise HTTPException(status_code=400, detail=f"Use /projects/{project_id}/regenerate for the video track")


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    deleted = ProjectRegistryService.delete_project(project_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found")
    project_dir = STORAGE_DIR / "projects" / project_id
    if project_dir.exists():
        shutil.rmtree(project_dir)
    return {"status": "deleted", "project_id": project_id}


@router.get("/projects/{project_id}/assets")
def get_project_assets(
    project_id: str,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectAssetService.get_assets(project_id)


def _project_snapshot(project_id: str, user_id: str):
    project = ProjectRegistryService.get_project(project_id, user_id=user_id)
    if not project:
        return None
    return {
        "status":       project.get("status"),
        "current_step": project.get("current_step"),
        "progress":     project.get("progress"),
    }


async def _event_stream(project_id: str, user_id: str):
    last_snapshot = None
    elapsed_since_heartbeat = 0
    poll_seconds = 1.5
    heartbeat_every = 15

    while True:
        snapshot = _project_snapshot(project_id, user_id)
        if snapshot is None:
            yield f"event: error\ndata: {json.dumps({'detail': 'Project not found'})}\n\n"
            return

        if snapshot != last_snapshot:
            full_state = ProjectFullStateService.load(project_id)
            payload = full_state if full_state else snapshot
            payload["status"]       = snapshot["status"]
            payload["current_step"] = snapshot["current_step"]
            payload["progress"]     = snapshot["progress"]
            if full_state:
                payload["audio_url"]    = to_url(payload.get("audio_path", ""))
                payload["video_url"]    = to_url(payload.get("video_path", ""))
                payload["subtitle_url"] = to_url(payload.get("subtitle_path", ""))
                payload["image_urls"]   = [
                    {**img, "url": to_url(img.get("image_path", ""))}
                    for img in payload.get("image_paths", [])
                ]
                payload["thumbnail_urls"] = [to_url(p) for p in payload.get("thumbnail_paths", [])]
            yield f"data: {json.dumps(payload)}\n\n"
            last_snapshot = snapshot
            elapsed_since_heartbeat = 0

        if snapshot["status"] in ("completed", "published", "failed"):
            return

        await asyncio.sleep(poll_seconds)
        elapsed_since_heartbeat += poll_seconds
        if elapsed_since_heartbeat >= heartbeat_every:
            yield ": heartbeat\n\n"
            elapsed_since_heartbeat = 0

        if snapshot["status"] in ("completed", "published", "failed"):
            return

        await asyncio.sleep(poll_seconds)
        elapsed_since_heartbeat += poll_seconds
        if elapsed_since_heartbeat >= heartbeat_every:
            yield ": heartbeat\n\n"
            elapsed_since_heartbeat = 0


@router.get("/projects/{project_id}/events")
async def project_events(
    project_id: str,
    current_user: User = Depends(get_current_user_sse),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return StreamingResponse(
        _event_stream(project_id, current_user.id),
        media_type="text/event-stream",
        headers={
            "Cache-Control":    "no-cache",
            "X-Accel-Buffering":"no",
            "Connection":       "keep-alive",
        },
    )


def _blog_track_snapshot(project_id: str):
    track = FormatTrackService.get(project_id, "blog")
    if not track:
        # The blog track row isn't created until the shared research + CIG
        # stage finishes and ProjectWorkflow fans out — report "queued"
        # rather than erroring, so the stream doesn't force the frontend's
        # EventSource into an error/reconnect loop during that window.
        return {"status": "queued", "current_step": "queued", "progress": 0}
    return {
        "status":       track.get("status"),
        "current_step": track.get("current_step"),
        "progress":     track.get("progress"),
    }


async def _blog_event_stream(project_id: str):
    last_snapshot = None
    elapsed_since_heartbeat = 0
    poll_seconds = 1.5
    heartbeat_every = 15

    while True:
        snapshot = _blog_track_snapshot(project_id)

        if snapshot != last_snapshot:
            full_state = BlogFullStateService.load(project_id)
            payload = full_state if full_state else dict(snapshot)
            payload["status"]       = snapshot["status"]
            payload["current_step"] = snapshot["current_step"]
            payload["progress"]     = snapshot["progress"]
            if full_state:
                payload["cover_image_url"] = to_url(payload.get("cover_image_path", ""))
            yield f"data: {json.dumps(payload)}\n\n"
            last_snapshot = snapshot
            elapsed_since_heartbeat = 0

        if snapshot["status"] in ("completed", "published", "failed"):
            return

        await asyncio.sleep(poll_seconds)
        elapsed_since_heartbeat += poll_seconds
        if elapsed_since_heartbeat >= heartbeat_every:
            yield ": heartbeat\n\n"
            elapsed_since_heartbeat = 0


def _social_track_snapshot(project_id: str):
    track = FormatTrackService.get(project_id, "social")
    if not track:
        return {"status": "queued", "current_step": "queued", "progress": 0}
    return {
        "status":       track.get("status"),
        "current_step": track.get("current_step"),
        "progress":     track.get("progress"),
    }


async def _social_event_stream(project_id: str):
    last_snapshot = None
    elapsed_since_heartbeat = 0
    poll_seconds = 1.5
    heartbeat_every = 15

    while True:
        snapshot = _social_track_snapshot(project_id)

        if snapshot != last_snapshot:
            full_state = SocialFullStateService.load(project_id)
            payload = full_state if full_state else dict(snapshot)
            payload["status"]       = snapshot["status"]
            payload["current_step"] = snapshot["current_step"]
            payload["progress"]     = snapshot["progress"]
            if full_state:
                payload["video_url"] = to_url(payload.get("video_path", ""))
                payload["audio_url"] = to_url(payload.get("audio_path", ""))
                payload["thumbnail_urls"] = [to_url(p) for p in payload.get("thumbnail_paths", [])]
            yield f"data: {json.dumps(payload)}\n\n"
            last_snapshot = snapshot
            elapsed_since_heartbeat = 0

        if snapshot["status"] in ("completed", "published", "failed"):
            return

        await asyncio.sleep(poll_seconds)
        elapsed_since_heartbeat += poll_seconds
        if elapsed_since_heartbeat >= heartbeat_every:
            yield ": heartbeat\n\n"
            elapsed_since_heartbeat = 0


def _podcast_track_snapshot(project_id: str):
    track = FormatTrackService.get(project_id, "podcast")
    if not track:
        return {"status": "queued", "current_step": "queued", "progress": 0}
    return {
        "status":       track.get("status"),
        "current_step": track.get("current_step"),
        "progress":     track.get("progress"),
    }


async def _podcast_event_stream(project_id: str):
    last_snapshot = None
    elapsed_since_heartbeat = 0
    poll_seconds = 1.5
    heartbeat_every = 15

    while True:
        snapshot = _podcast_track_snapshot(project_id)

        if snapshot != last_snapshot:
            full_state = PodcastFullStateService.load(project_id)
            payload = full_state if full_state else dict(snapshot)
            payload["status"]       = snapshot["status"]
            payload["current_step"] = snapshot["current_step"]
            payload["progress"]     = snapshot["progress"]
            if full_state:
                payload["audio_url"]     = to_url(payload.get("audio_path", ""))
                payload["audio_wav_url"] = to_url(payload.get("audio_wav_path", ""))
            yield f"data: {json.dumps(payload)}\n\n"
            last_snapshot = snapshot
            elapsed_since_heartbeat = 0

        if snapshot["status"] in ("completed", "published", "failed"):
            return

        await asyncio.sleep(poll_seconds)
        elapsed_since_heartbeat += poll_seconds
        if elapsed_since_heartbeat >= heartbeat_every:
            yield ": heartbeat\n\n"
            elapsed_since_heartbeat = 0


def _social_posts_track_snapshot(project_id: str):
    track = FormatTrackService.get(project_id, "social_posts")
    if not track:
        return {"status": "queued", "current_step": "queued", "progress": 0}
    return {"status": track.get("status"), "current_step": track.get("current_step"), "progress": track.get("progress")}


async def _social_posts_event_stream(project_id: str):
    last_snapshot = None
    while True:
        snapshot = _social_posts_track_snapshot(project_id)
        if snapshot != last_snapshot:
            full_state = SocialPostsFullStateService.load(project_id)
            payload = full_state if full_state else dict(snapshot)
            payload.update(snapshot)
            yield f"data: {json.dumps(payload)}\n\n"
            last_snapshot = snapshot
        if snapshot["status"] in ("completed", "published", "failed"):
            return
        await asyncio.sleep(1.5)


@router.get("/projects/{project_id}/tracks/{format}/events")
async def track_events(
    project_id: str,
    format: str,
    current_user: User = Depends(get_current_user_sse),
):
    """
    Per-track SSE stream, used by the workspace page's format tabs.

    Video predates the multi-track model and still lives on the Project
    row itself, so its live updates are just the existing project-level
    event stream reused here. Blog is polled from FormatTrack + its own
    blog_state.json instead of the Project row.
    """
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    sse_headers = {
        "Cache-Control":     "no-cache",
        "X-Accel-Buffering": "no",
        "Connection":        "keep-alive",
    }

    if format == "video":
        return StreamingResponse(
            _event_stream(project_id, current_user.id),
            media_type="text/event-stream",
            headers=sse_headers,
        )

    if format == "blog":
        if "blog" not in (project.get("formats") or []):
            raise HTTPException(status_code=400, detail="This project has no blog track")
        return StreamingResponse(
            _blog_event_stream(project_id),
            media_type="text/event-stream",
            headers=sse_headers,
        )

    if format == "social":
        if "social" not in (project.get("formats") or []):
            raise HTTPException(status_code=400, detail="This project has no social track")
        return StreamingResponse(
            _social_event_stream(project_id),
            media_type="text/event-stream",
            headers=sse_headers,
        )

    if format == "podcast":
        if "podcast" not in (project.get("formats") or []):
            raise HTTPException(status_code=400, detail="This project has no podcast track")
        return StreamingResponse(
            _podcast_event_stream(project_id),
            media_type="text/event-stream",
            headers=sse_headers,
        )

    if format == "social_posts":
        if "social_posts" not in (project.get("formats") or []):
            raise HTTPException(status_code=400, detail="This project has no Social Posts track")
        return StreamingResponse(_social_posts_event_stream(project_id), media_type="text/event-stream", headers=sse_headers)

    raise HTTPException(status_code=400, detail=f"Live events not yet available for format: {format}")


@router.post("/projects/{project_id}/skip-publish")
def skip_publish(
    project_id: str,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    state_data = ProjectFullStateService.load(project_id)
    if state_data:
        state_data["status"]       = "completed"
        state_data["current_step"] = "completed"
        state_data["progress"]     = 100
        project_dir = STORAGE_DIR / "projects" / project_id
        with open(project_dir / "state.json", "w", encoding="utf-8") as f:
            json.dump(state_data, f, indent=2, ensure_ascii=False)

    ProjectRegistryService.update_project(
        project_id,
        {"status": "completed", "current_step": "completed", "progress": 100},
    )
    return {"status": "completed", "project_id": project_id}


@router.get("/calendar/publications")
def get_calendar_publications(
    start: datetime = Query(...),
    end: datetime = Query(...),
    status: str = Query("all"),
    format: str = Query("all"),
    platform: str = Query("all"),
    current_user: User = Depends(get_current_user),
):
    if start.tzinfo is None or end.tzinfo is None or end <= start:
        raise HTTPException(status_code=400, detail="A valid timezone-aware calendar date range is required.")
    if status not in {"all", "scheduling", "scheduled", "published", "failed", "cancelled"}:
        raise HTTPException(status_code=400, detail="Unknown publication status filter.")
    if format not in {"all", "video", "social", "blog"}:
        raise HTTPException(status_code=400, detail="Unknown format filter.")
    if platform not in {"all", "youtube", "wordpress"}:
        raise HTTPException(status_code=400, detail="Unknown platform filter.")

    now = datetime.now(timezone.utc)
    # Platforms publish scheduled posts independently. Refresh overdue records
    # while the user is viewing the calendar so status survives app restarts.
    for record_id in PublicationRecordService.due_for_refresh(
        current_user.id, before=now, checked_before=now - timedelta(minutes=2),
    ):
        try:
            PublicationSchedulerService.refresh(record_id)
        except Exception as exc:
            print(f"[Calendar] Status refresh failed for {record_id}: {exc}")

    events = PublicationRecordService.list_for_user(
        user_id=current_user.id, start=start, end=end,
        status=status, fmt=format, platform=platform,
    )
    return {"publications": events}


@router.post("/calendar/publications")
def schedule_publication(
    body: SchedulePublicationRequest,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(body.project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    if body.format not in {"video", "social", "blog"}:
        raise HTTPException(status_code=400, detail="Calendar scheduling currently supports Video, Shorts, and Blog.")
    if body.scheduled_at.tzinfo is None:
        raise HTTPException(status_code=400, detail="Choose a date and time with a timezone.")
    scheduled_at = body.scheduled_at.astimezone(timezone.utc)
    if scheduled_at <= datetime.now(timezone.utc) + timedelta(minutes=1):
        raise HTTPException(status_code=400, detail="Choose a publish time at least one minute in the future.")

    formats = project.get("formats") or ["video"]
    if isinstance(formats, str):
        try:
            formats = json.loads(formats)
        except Exception:
            formats = ["video"]
    if body.format not in formats:
        raise HTTPException(status_code=400, detail="That format is not part of this project.")

    platform = "wordpress" if body.format == "blog" else "youtube"
    project_tracks = FormatTrackService.get_all(body.project_id)
    video_track = next((t for t in project_tracks if t.get("format") == "video"), None)
    if body.format == "video":
        state = ProjectFullStateService.load(body.project_id)
        if not state or (video_track or {}).get("status", project.get("status")) not in {"completed", "awaiting_publish", "published"}:
            raise HTTPException(status_code=409, detail="The video must finish generating before it can be scheduled.")
        title = (state.get("seo_data") or {}).get("title") or state.get("topic") or project.get("topic")
    elif body.format == "blog":
        state = BlogFullStateService.load(body.project_id)
        track = FormatTrackService.get(body.project_id, "blog") or {}
        if not state or track.get("status") not in {"completed", "awaiting_publish", "published"}:
            raise HTTPException(status_code=409, detail="The blog must finish generating before it can be scheduled.")
        title = (state.get("blog_content") or {}).get("title") or project.get("topic")
    else:
        state = SocialFullStateService.load(body.project_id)
        track = FormatTrackService.get(body.project_id, "social") or {}
        if not state or track.get("status") not in {"completed", "awaiting_publish", "published"}:
            raise HTTPException(status_code=409, detail="The Short must finish generating before it can be scheduled.")
        title = (state.get("seo_data") or {}).get("title") or project.get("topic")

    if (state.get("publish_data") or {}).get("platforms", {}).get(platform):
        raise HTTPException(status_code=409, detail="This item has already been published. It can’t be scheduled again.")
    if body.format == "blog" and not (state.get("blog_content") or {}).get("title"):
        raise HTTPException(status_code=409, detail="The blog content is not ready to publish.")
    if body.format in {"video", "social"} and not state.get("video_path"):
        raise HTTPException(status_code=409, detail="The rendered video is not ready to publish.")

    record_id = None
    try:
        record_id = PublicationRecordService.create_scheduling(
            user_id=current_user.id,
            project_id=body.project_id,
            fmt=body.format,
            platform=platform,
            title=title,
            thumbnail_url="",
            scheduled_at=scheduled_at,
            timezone_name=body.timezone,
        )
        schedule_publication_task.delay(record_id)
        return {"status": "scheduling", "publication_id": record_id}
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception as exc:
        if record_id:
            PublicationRecordService.update(record_id, status="failed", last_error=str(exc)[:2000])
        raise HTTPException(status_code=503, detail=f"Could not queue this schedule. Is Celery running? {exc}")


@router.put("/calendar/publications/{publication_id}")
def reschedule_publication(
    publication_id: str,
    body: ReschedulePublicationRequest,
    current_user: User = Depends(get_current_user),
):
    if not PublicationRecordService.get_owned(publication_id, current_user.id):
        raise HTTPException(status_code=404, detail="Publication not found.")
    if body.scheduled_at.tzinfo is None:
        raise HTTPException(status_code=400, detail="Choose a date and time with a timezone.")
    scheduled_at = body.scheduled_at.astimezone(timezone.utc)
    if scheduled_at <= datetime.now(timezone.utc) + timedelta(minutes=1):
        raise HTTPException(status_code=400, detail="Choose a publish time at least one minute in the future.")
    try:
        return PublicationSchedulerService.reschedule(publication_id, scheduled_at, body.timezone)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Could not update the platform schedule: {exc}")


@router.delete("/calendar/publications/{publication_id}")
def cancel_publication(
    publication_id: str,
    current_user: User = Depends(get_current_user),
):
    if not PublicationRecordService.get_owned(publication_id, current_user.id):
        raise HTTPException(status_code=404, detail="Publication not found.")
    try:
        return PublicationSchedulerService.cancel(publication_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Could not cancel the platform schedule: {exc}")
