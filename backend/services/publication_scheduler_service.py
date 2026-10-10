from datetime import datetime, timezone
from pathlib import Path
import re

from config.database import SessionLocal
from models.db_models import PlatformConnection, PublicationRecord
from models.project_state import ProjectState
from models.blog_track_state import BlogTrackState
from models.social_track_state import SocialTrackState
from services.blog_full_state_service import BlogFullStateService
from services.blog_publish_service import BlogPublishService
from services.format_track_service import FormatTrackService
from services.project_full_state_service import ProjectFullStateService
from services.publication_record_service import PublicationRecordService, as_utc_naive
from services.publish_service import PublishService
from services.social_full_state_service import SocialFullStateService
from services.wordpress_service import WordPressService
from services.youtube_upload_service import YouTubeUploadService


def _filtered_state(data: dict, cls):
    fields = set(cls.__dataclass_fields__.keys())
    return cls(**{key: value for key, value in data.items() if key in fields})


def _youtube_id(url: str) -> str:
    match = re.search(r"[?&]v=([^&]+)", url or "")
    return match.group(1) if match else ""


def _youtube_time(value: datetime) -> str:
    normalized = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
    return normalized.isoformat().replace("+00:00", "Z")


class PublicationSchedulerService:
    @staticmethod
    def _connection(user_id: str, platform: str):
        db = SessionLocal()
        try:
            row = db.query(PlatformConnection).filter(
                PlatformConnection.user_id == user_id,
                PlatformConnection.platform == platform,
            ).first()
            if not row:
                raise ValueError(f"{platform.title()} is not connected. Connect it in Settings first.")
            return {
                "access_token": row.access_token or "",
                "refresh_token": row.refresh_token or "",
                "site_url": row.channel_id or "",
                "username": row.refresh_token or "",
                "app_password": row.access_token or "",
            }
        finally:
            db.close()

    @staticmethod
    def _sync_project_published(record, published_at: datetime, external_url: str = ""):
        """Copy the confirmed platform publication into the project's saved state."""
        url = external_url or record.external_url or ""
        if not url and record.platform == "youtube" and record.external_id:
            url = f"https://www.youtube.com/watch?v={record.external_id}"
        published_iso = published_at.isoformat()
        if record.format == "video":
            data = ProjectFullStateService.load(record.project_id)
            if not data:
                raise ValueError("The project state is missing while saving its published YouTube link.")
            state = _filtered_state(data, ProjectState)
            state.user_id = record.user_id
            publish_data = dict(state.publish_data or {})
            platforms = dict(publish_data.get("platforms") or {})
            platforms[record.platform] = url
            publish_data.update({"status": "published", "published_at": published_iso, "platforms": platforms})
            if state.publish_data != publish_data:
                state.publish_data = publish_data
                ProjectFullStateService.save(state)
            from services.project_status_service import ProjectStatusService
            ProjectStatusService.mark_published(record.project_id)
            return

        if record.format == "social":
            data = SocialFullStateService.load(record.project_id)
            if not data:
                raise ValueError("The Short state is missing while saving its published YouTube link.")
            state = _filtered_state(data, SocialTrackState)
            state.user_id = record.user_id
            publish_data = dict(state.publish_data or {})
            platforms = dict(publish_data.get("platforms") or {})
            platforms[record.platform] = url
            publish_data.update({"status": "published", "published_at": published_iso, "platforms": platforms})
            if state.publish_data != publish_data:
                state.publish_data = publish_data
                SocialFullStateService.save(state)
            FormatTrackService.mark_published(record.project_id, "social")
            return

        if record.format == "blog":
            data = BlogFullStateService.load(record.project_id)
            if not data:
                raise ValueError("The blog state is missing while saving its published WordPress link.")
            state = _filtered_state(data, BlogTrackState)
            state.user_id = record.user_id
            publish_data = dict(state.publish_data or {})
            platforms = dict(publish_data.get("platforms") or {})
            platforms[record.platform] = url
            publish_data.update({"status": "published", "published_at": published_iso, "platforms": platforms})
            if state.publish_data != publish_data:
                state.publish_data = publish_data
                BlogFullStateService.save(state)
            FormatTrackService.mark_published(record.project_id, "blog")

    @staticmethod
    def execute(record_id: str):
        record = PublicationRecordService.get(record_id)
        if not record or record.status != "scheduling":
            return
        try:
            if record.format == "blog":
                data = BlogFullStateService.load(record.project_id)
                if not data:
                    raise ValueError("The generated blog content could not be found.")
                state = _filtered_state(data, BlogTrackState)
                state.user_id = record.user_id
                if not state.blog_content:
                    raise ValueError("The blog is not ready to publish yet.")
                result = BlogPublishService.publish(
                    state,
                    scheduled_at=record.scheduled_at.replace(tzinfo=timezone.utc),
                    timezone_name=record.timezone,
                )
                post_url = result.get("platforms", {}).get("wordpress", "")
                if not post_url:
                    raise ValueError("WordPress did not return a scheduled post. Check the WordPress connection and try again.")
                post_id = result.get("external_id")
                if not post_id:
                    post_id = result.get("post_id")
                PublicationRecordService.update(
                    record_id, status="scheduled", external_id=str(post_id or ""),
                    external_url=post_url, last_error=None,
                )
                state.publish_data = result
                BlogFullStateService.save(state)
                return

            if record.format == "video":
                data = ProjectFullStateService.load(record.project_id)
                if not data:
                    raise ValueError("The generated video could not be found.")
                state = _filtered_state(data, ProjectState)
                state.user_id = record.user_id
            elif record.format == "social":
                data = SocialFullStateService.load(record.project_id)
                if not data:
                    raise ValueError("The generated Short could not be found.")
                state = _filtered_state(data, SocialTrackState)
                state.user_id = record.user_id
            else:
                raise ValueError("Scheduling is currently available for Video, Shorts, and Blog.")

            if not state.video_path or not Path(state.video_path).is_file():
                raise ValueError("The rendered video file is missing. Regenerate the video before scheduling it.")
            url = PublishService._publish_youtube(
                state,
                publish_at=_youtube_time(record.scheduled_at),
                strict=True,
                record_calendar=False,
            )
            video_id = _youtube_id(url)
            if not video_id:
                raise ValueError("YouTube did not return a video ID for the scheduled upload.")
            title = (state.seo_data or {}).get("title") or state.topic
            PublicationRecordService.update(
                record_id, status="scheduled", external_id=video_id,
                external_url=url, title=title, last_error=None,
            )
        except Exception as exc:
            print(f"[PublicationScheduler] Could not schedule {record.format} publication {record_id}: {exc}")
            PublicationRecordService.update(record_id, status="failed", last_error=str(exc)[:2000])

    @staticmethod
    def refresh(record_id: str):
        record = PublicationRecordService.get(record_id)
        if not record or record.status != "scheduled" or not record.external_id:
            return
        connection = PublicationSchedulerService._connection(record.user_id, record.platform)
        now = datetime.now(timezone.utc)
        try:
            if record.platform == "youtube":
                status = YouTubeUploadService.get_status(
                    connection["access_token"], connection["refresh_token"], record.external_id,
                )
                if status and status.get("privacyStatus") == "public":
                    published_at = record.scheduled_at or now
                    if status.get("publishedAt"):
                        try:
                            published_at = datetime.fromisoformat(status["publishedAt"].replace("Z", "+00:00"))
                        except ValueError:
                            pass
                    PublicationSchedulerService._sync_project_published(record, published_at)
                    PublicationRecordService.update(
                        record_id, status="published", published_at=published_at,
                        checked_at=now, last_error=None,
                    )
                elif status and status.get("privacyStatus") == "private" and not status.get("publishAt"):
                    PublicationRecordService.update(
                        record_id, status="cancelled", checked_at=now,
                        last_error="The YouTube schedule was removed from the platform.",
                    )
                else:
                    PublicationRecordService.update(record_id, checked_at=now)
            elif record.platform == "wordpress":
                post = WordPressService.get_post(
                    connection["site_url"], connection["username"], connection["app_password"], record.external_id,
                )
                if post.get("status") == "publish":
                    published_at = record.scheduled_at or now
                    try:
                        if post.get("date_gmt"):
                            published_at = datetime.fromisoformat(post["date_gmt"].replace("Z", "+00:00"))
                    except ValueError:
                        pass
                    post_url = post.get("link") or record.external_url
                    PublicationSchedulerService._sync_project_published(record, published_at, post_url)
                    PublicationRecordService.update(
                        record_id, status="published", published_at=published_at,
                        external_url=post_url,
                        checked_at=now, last_error=None,
                    )
                elif post.get("status") in {"draft", "private", "trash"}:
                    PublicationRecordService.update(
                        record_id, status="cancelled", checked_at=now,
                        last_error="The post is no longer scheduled on WordPress.",
                    )
                else:
                    PublicationRecordService.update(record_id, checked_at=now)
        except Exception as exc:
            PublicationRecordService.update(record_id, checked_at=now, last_error=str(exc)[:2000])

    @staticmethod
    def reschedule(record_id: str, scheduled_at: datetime, timezone_name: str):
        record = PublicationRecordService.get(record_id)
        if not record or record.status != "scheduled":
            raise ValueError("Only scheduled publications can be rescheduled.")
        connection = PublicationSchedulerService._connection(record.user_id, record.platform)
        if record.platform == "youtube":
            YouTubeUploadService.reschedule(
                connection["access_token"], connection["refresh_token"], record.external_id,
                _youtube_time(scheduled_at),
            )
        elif record.platform == "wordpress":
            WordPressService.update_post(
                connection["site_url"], connection["username"], connection["app_password"],
                record.external_id, scheduled_at=scheduled_at,
            )
        return PublicationRecordService.update(
            record_id, scheduled_at=as_utc_naive(scheduled_at), timezone=timezone_name,
            checked_at=None, last_error=None,
        )

    @staticmethod
    def cancel(record_id: str):
        record = PublicationRecordService.get(record_id)
        if not record or record.status != "scheduled":
            raise ValueError("Only scheduled publications can be cancelled.")
        connection = PublicationSchedulerService._connection(record.user_id, record.platform)
        if record.platform == "youtube":
            YouTubeUploadService.reschedule(
                connection["access_token"], connection["refresh_token"], record.external_id, None,
            )
        elif record.platform == "wordpress":
            WordPressService.update_post(
                connection["site_url"], connection["username"], connection["app_password"],
                record.external_id, status="draft",
            )
        return PublicationRecordService.update(record_id, status="cancelled", last_error=None)
