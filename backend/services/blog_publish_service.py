import json
import html
import re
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
    def _slug(value: str) -> str:
        return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", value.lower())).strip("-") or "section"

    @staticmethod
    def _article_html(blog: dict, body: str, image_attribution: dict | None = None) -> str:
        """Render optional blog modules as safe, semantic HTML around the article body."""
        rendered_body = markdown_lib.markdown(body)
        rendered_body = rendered_body.replace(
            "<blockquote>",
            '<blockquote style="border-left:4px solid #f59e0b;padding:12px 16px;background:#fffbeb;border-radius:8px;margin:16px 0">',
        )
        headings = [
            s.get("heading", "").strip()
            for s in blog.get("sections", [])
            if isinstance(s, dict) and s.get("heading", "").strip()
            and any(
                isinstance(block, dict) and (str(block.get("text", "")).strip() or block.get("items"))
                for block in s.get("blocks", [])
            )
        ]
        # Match section headings to their generated H2s to give TOC links stable targets.
        for heading in headings:
            escaped_heading = html.escape(heading)
            rendered_body = rendered_body.replace(
                f"<h2>{escaped_heading}</h2>",
                f'<h2 id="{BlogPublishService._slug(heading)}">{escaped_heading}</h2>', 1,
            )
        layout = blog.get("layout") or {}
        before = []
        after = []
        if layout.get("table_of_contents") and len(headings) >= 2:
            links = "".join(f'<li><a href="#{BlogPublishService._slug(h)}">{html.escape(h)}</a></li>' for h in headings)
            before.append(f'<nav class="table-of-contents"><h2>Contents</h2><ul>{links}</ul></nav>')
        takeaways = [html.escape(str(x)) for x in blog.get("key_takeaways", []) if str(x).strip()]
        if layout.get("key_takeaways") and takeaways:
            items = "".join(f"<li>{item}</li>" for item in takeaways)
            before.append(f'<aside class="key-takeaways" style="border-left:4px solid #3b82f6;padding:16px 20px;background:#eff6ff;border-radius:8px;margin:20px 0"><h2>Key Takeaways</h2><ul>{items}</ul></aside>')
        attribution = image_attribution or {}
        if attribution.get("kind") != "ai_generated" and attribution.get("kind") != "uploaded" and attribution:
            title = html.escape(str(attribution.get("title") or "Online image"))
            source_name = html.escape(str(attribution.get("source_name") or "Image source"))
            source_url = str(attribution.get("source_url") or "")
            if source_url.startswith(("https://", "http://")):
                source = f'<a href="{html.escape(source_url, quote=True)}" rel="noopener noreferrer">{source_name}</a>'
            else:
                source = source_name
            license_note = html.escape(str(attribution.get("license") or "License details not verified; check the source."))
            before.append(f'<p class="image-attribution"><small>Cover image: {title} — {source}. {license_note}</small></p>')
        pros_cons = blog.get("pros_cons") or {}
        pros = [html.escape(str(x)) for x in pros_cons.get("pros", []) if str(x).strip()]
        cons = [html.escape(str(x)) for x in pros_cons.get("cons", []) if str(x).strip()]
        if pros or cons:
            rows = "".join(
                f"<tr><td>{pros[i] if i < len(pros) else ''}</td><td>{cons[i] if i < len(cons) else ''}</td></tr>"
                for i in range(max(len(pros), len(cons)))
            )
            after.append(f'<section><h2>Pros and Cons</h2><table><thead><tr><th>Pros</th><th>Cons</th></tr></thead><tbody>{rows}</tbody></table></section>')
        if layout.get("faqs"):
            faqs = []
            for item in blog.get("faqs", []):
                if isinstance(item, dict) and item.get("question") and item.get("answer"):
                    faqs.append(f'<details><summary>{html.escape(str(item["question"]))}</summary><p>{html.escape(str(item["answer"]))}</p></details>')
            if faqs:
                after.append('<section><h2>Frequently Asked Questions</h2>' + "".join(faqs) + "</section>")
        return "\n".join(before) + rendered_body + "\n" + "\n".join(after)

    @staticmethod
    def publish(state, scheduled_at=None, timezone_name="UTC") -> dict:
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
            "status":       "scheduled" if scheduled_at else "published",
            "project_id":   state.project_id,
            "published_at": None if scheduled_at else datetime.now().isoformat(),
            "scheduled_at": scheduled_at.isoformat() if scheduled_at else None,
            "platforms":    {},
        }

        wp_result = BlogPublishService._publish_wordpress(
            state,
            status="future" if scheduled_at else "publish",
            scheduled_at=scheduled_at,
            strict=bool(scheduled_at),
        )
        if wp_result.get("url"):
            publish_data["platforms"]["wordpress"] = wp_result["url"]
            publish_data["post_id"] = wp_result.get("post_id")
            publish_data["external_id"] = wp_result.get("post_id")

        with open(publish_file, "w", encoding="utf-8") as f:
            json.dump(publish_data, f, indent=2, ensure_ascii=False)

        if not scheduled_at and wp_result.get("url"):
            from services.publication_record_service import PublicationRecordService
            PublicationRecordService.record_published(
                user_id=getattr(state, "user_id", ""), project_id=state.project_id,
                fmt="blog", platform="wordpress", title=blog.get("title", state.topic),
                url=wp_result["url"], external_id=wp_result.get("post_id"),
                thumbnail_url=getattr(state, "cover_image_path", ""),
            )
        return publish_data

    @staticmethod
    def _publish_wordpress(state, status="publish", scheduled_at=None, strict=False) -> dict:
        db = SessionLocal()
        try:
            conn = db.query(PlatformConnection).filter(
                PlatformConnection.user_id == getattr(state, "user_id", ""),
                PlatformConnection.platform == "wordpress",
            ).first()
            if not conn:
                print("[BlogPublishService] No WordPress connection found for user — skipping publish.")
                if strict:
                    raise ValueError("WordPress is not connected. Connect it in Settings before scheduling a blog post.")
                return {}

            site_url     = conn.channel_id      # site_url stored here, see wordpress_routes.py
            username     = conn.refresh_token    # username stored here, see wordpress_routes.py
            app_password = conn.access_token

            blog = state.blog_content or {}
            title = blog.get("title", state.topic)
            body = BlogCompilerService.recover_markdown_body(blog)
            body_html = BlogPublishService._article_html(blog, body, getattr(state, "cover_image_attribution", {}))
            excerpt = blog.get("meta_description", "")
            tags = blog.get("tags", []) or []
            from services.brand_profile_service import BrandProfileService
            blog_profile = BrandProfileService.section(state.brand_profile, "blog")
            tags = list(dict.fromkeys([*tags, *BrandProfileService._lines(blog_profile.get("wordpress_tags"))]))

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

            category_ids = []
            category_name = str(blog_profile.get("wordpress_category") or "").strip()
            if category_name:
                try:
                    category_ids = WordPressService.resolve_categories(site_url, username, app_password, [category_name])
                except Exception as e:
                    print(f"[BlogPublishService] Category resolution failed: {e} — publishing without category override.")

            result = WordPressService.publish_post(
                site_url=site_url,
                username=username,
                app_password=app_password,
                title=title,
                content_html=body_html,
                excerpt=excerpt,
                tags=tag_ids,
                categories=category_ids,
                featured_media_id=featured_media_id,
                status=status,
                scheduled_at=scheduled_at,
            )
            print(f"[BlogPublishService] WordPress {status} successful: {result.get('url')}")
            return result
        except Exception as e:
            print(f"[BlogPublishService] WordPress publish failed: {e}")
            if strict:
                raise
            return {}
        finally:
            db.close()
