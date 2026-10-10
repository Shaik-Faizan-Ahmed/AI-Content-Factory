import json
from datetime import datetime
import markdown as markdown_lib

from config.database import SessionLocal
from models.db_models import PlatformConnection
from services.storage_service import StorageService
from services.wordpress_service import WordPressService
from services.blog_compiler_service import BlogCompilerService


class BlogPublishService:
    """
    Publishes a compiled blog post to WordPress. Mirrors the shape of the
    video track's PublishService: writes a publish.json record and returns
    a dict with a "platforms" map, so the frontend's publish-status
    handling doesn't need format-specific branching.

    If the user hasn't connected WordPress, this skips gracefully (same
    behaviour as PublishService._publish_youtube when YouTube isn't
    connected) rather than failing the whole blog pipeline over a missing
    integration.
    """

    @staticmethod
    def publish(state) -> dict:
        blog = dict(state.blog_content or {})
        body = BlogCompilerService.recover_markdown_body(blog)
        word_count = len(body.split())
        if word_count < 35:
            raise ValueError(
                f"Refusing to publish an incomplete blog article ({word_count} words). "
                "Regenerate the blog content first."
            )
        blog["body"] = body
        state.blog_content = blog

        publish_dir = StorageService.get_project_path(state.project_id) / "blog_publish"
        publish_dir.mkdir(parents=True, exist_ok=True)
        publish_file = publish_dir / "publish.json"

        publish_data = {
            "status":       "published",
            "project_id":   state.project_id,
            "published_at": datetime.now().isoformat(),
            "platforms":    {},
        }

        wp_url = BlogPublishService._publish_wordpress(state)
        if wp_url:
            publish_data["platforms"]["wordpress"] = wp_url

        with open(publish_file, "w", encoding="utf-8") as f:
            json.dump(publish_data, f, indent=2, ensure_ascii=False)

        return publish_data

    @staticmethod
    def _publish_wordpress(state) -> str:
        db = SessionLocal()
        try:
            conn = db.query(PlatformConnection).filter(
                PlatformConnection.user_id == getattr(state, "user_id", ""),
                PlatformConnection.platform == "wordpress",
            ).first()
            if not conn:
                print("[BlogPublishService] No WordPress connection found for user — skipping publish.")
                return ""

            site_url     = conn.channel_id      # site_url stored here, see wordpress_routes.py
            username     = conn.refresh_token    # username stored here, see wordpress_routes.py
            app_password = conn.access_token

            blog = state.blog_content or {}
            title = blog.get("title", state.topic)
            body = BlogCompilerService.recover_markdown_body(blog)
            body_html = markdown_lib.markdown(body)
            excerpt = blog.get("meta_description", "")
            tags = blog.get("tags", []) or []

            featured_media_id = None
            if getattr(state, "cover_image_path", ""):
                try:
                    media = WordPressService.upload_media(
                        site_url=site_url,
                        username=username,
                        app_password=app_password,
                        file_path=state.cover_image_path,
                        filename="cover.png",
                        mime_type="image/png",
                    )
                    featured_media_id = media.get("id")
                except Exception as e:
                    print(f"[BlogPublishService] Cover image upload failed: {e} — publishing without featured image.")

            tag_ids = []
            if tags:
                try:
                    tag_ids = WordPressService.resolve_tags(
                        site_url=site_url,
                        username=username,
                        app_password=app_password,
                        tag_names=tags,
                    )
                except Exception as e:
                    print(f"[BlogPublishService] Tag resolution failed: {e} — publishing without tags.")

            result = WordPressService.publish_post(
                site_url=site_url,
                username=username,
                app_password=app_password,
                title=title,
                content_html=body_html,
                excerpt=excerpt,
                tags=tag_ids,
                featured_media_id=featured_media_id,
            )
            print(f"[BlogPublishService] WordPress publish successful: {result.get('url')}")
            return result.get("url", "")
        except Exception as e:
            print(f"[BlogPublishService] WordPress publish failed: {e}")
            return ""
        finally:
            db.close()
