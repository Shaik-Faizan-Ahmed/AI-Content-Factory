import json
from datetime import datetime
from pathlib import Path
from config.database import SessionLocal
from models.db_models import PlatformConnection
from services.storage_service import StorageService
from services.youtube_upload_service import YouTubeUploadService


class PublishService:

    @staticmethod
    def publish(state) -> dict:
        publish_dir  = StorageService.get_publish_path(state.project_id)
        publish_file = publish_dir / "publish.json"

        publish_data = {
            "status":           "published",
            "project_id":       state.project_id,
            "video_path":       state.video_path,
            "thumbnail_paths":  state.thumbnail_paths,
            "published_at":     datetime.now().isoformat(),
            "platforms":        {},
        }

        platforms = getattr(state, "publish_platforms", ["youtube"])

        if "youtube" in platforms:
            yt_url = PublishService._publish_youtube(state)
            if yt_url:
                publish_data["platforms"]["youtube"] = yt_url

        with open(publish_file, "w", encoding="utf-8") as f:
            json.dump(publish_data, f, indent=4, ensure_ascii=False)

        return publish_data

    @staticmethod
    def _publish_youtube(state, publish_at: str | None = None, strict: bool = False, record_calendar: bool = True) -> str:
        db = SessionLocal()
        try:
            conn = db.query(PlatformConnection).filter(
                PlatformConnection.user_id == getattr(state, "user_id", ""),
                PlatformConnection.platform == "youtube",
            ).first()
            if not conn:
                print("No YouTube connection found for user — skipping upload.")
                if strict:
                    raise ValueError("YouTube is not connected. Connect it in Settings before scheduling this video.")
                return ""

            thumbnail_path = state.thumbnail_paths[0] if state.thumbnail_paths else ""

            seo_data = dict(state.seo_data or {})
            # Shorts/Reels-style tracks (caption_style == "centered") tag
            # #Shorts into the title/description. YouTube has no separate
            # Shorts upload endpoint -- the same videos().insert() call
            # below handles both; YouTube auto-classifies a vertical,
            # short-duration upload as a Short, and #Shorts makes that
            # classification reliable rather than left to inference.
            if getattr(state, "caption_style", "") == "centered":
                title = seo_data.get("title", "")
                if "#shorts" not in title.lower():
                    seo_data["title"] = f"{title} #Shorts".strip()
                description = seo_data.get("description", "")
                if "#shorts" not in description.lower():
                    seo_data["description"] = f"{description}\n\n#Shorts".strip()

            url = YouTubeUploadService.upload(
                access_token   = conn.access_token,
                refresh_token  = conn.refresh_token,
                video_path     = state.video_path,
                thumbnail_path = thumbnail_path,
                seo_data       = seo_data,
                publish_at     = publish_at,
            )
            print(f"YouTube {'scheduled' if publish_at else 'upload'} successful: {url}")
            if record_calendar and not publish_at:
                try:
                    from services.publication_record_service import PublicationRecordService
                    fmt = "social" if getattr(state, "parent_project_id", "") else "video"
                    real_project_id = getattr(state, "parent_project_id", "") or state.project_id
                    PublicationRecordService.record_published(
                        user_id=getattr(state, "user_id", ""), project_id=real_project_id,
                        fmt=fmt, platform="youtube", title=seo_data.get("title") or state.topic,
                        url=url, external_id=url.rsplit("v=", 1)[-1],
                    )
                except Exception as record_error:
                    print(f"[PublishService] Could not save calendar history: {record_error}")
            return url
        except Exception as e:
            print(f"YouTube upload failed: {e}")
            if strict:
                raise
            return ""
        finally:
            db.close()
