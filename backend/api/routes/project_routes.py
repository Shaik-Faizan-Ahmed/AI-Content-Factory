import json
import shutil
import asyncio
from dataclasses import asdict
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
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
from services.blog_full_state_service import BlogFullStateService
from models.project_state import ProjectState
from models.blog_track_state import BlogTrackState
from models.db_models import User
from tasks.pipeline_tasks import regenerate_stage_task, regenerate_blog_stage_task
from pathlib import Path

router = APIRouter()

BASE_URL = "http://localhost:8000"
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BACKEND_DIR / "storage"

VALID_STATE_FIELDS = set(ProjectState.__dataclass_fields__.keys())


def build_state(data: dict) -> ProjectState:
    filtered = {k: v for k, v in data.items() if k in VALID_STATE_FIELDS}
    return ProjectState(**filtered)


def to_url(path: str) -> str:
    if not path:
        return ""
    p = Path(path).resolve()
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
    )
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
        if not p.get("thumbnail_url"):
            thumb = get_thumbnail_url_from_state(p["project_id"])
            if thumb:
                p["thumbnail_url"] = thumb
                ProjectRegistryService.update_project(p["project_id"], {"thumbnail_url": thumb})
    return projects


@router.get("/projects/{project_id}")
def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
):
    project = ProjectRegistryService.get_project(project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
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

    raise HTTPException(status_code=400, detail=f"Use /projects/{project_id}/republish for the video track")


class TrackContinueRequest(BaseModel):
    stage: str


class TrackRegenerateRequest(BaseModel):
    stage: str


VALID_BLOG_FIELDS = set(BlogTrackState.__dataclass_fields__.keys())


def build_blog_state(data: dict) -> BlogTrackState:
    filtered = {k: v for k, v in data.items() if k in VALID_BLOG_FIELDS}
    return BlogTrackState(**filtered)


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
        state["cover_image_url"] = to_url(state.get("cover_image_path", ""))
        return state

    raise HTTPException(status_code=400, detail=f"Unknown format: {format}")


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
