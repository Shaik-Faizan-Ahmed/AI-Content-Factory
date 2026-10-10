import json
import urllib.request
import urllib.error
import urllib.parse
import base64
from datetime import datetime, timezone


class WordPressService:
    """
    Handles WordPress REST API communication.

    Authentication uses Application Passwords (WP 5.6+).
    Never stores or uses the user's main WP login password.
    """

    @staticmethod
    def _auth_header(username: str, app_password: str) -> str:
        creds = f"{username}:{app_password}".encode("utf-8")
        return "Basic " + base64.b64encode(creds).decode("utf-8")

    @staticmethod
    def _base_url(site_url: str) -> str:
        return site_url.rstrip("/") + "/wp-json/wp/v2"

    @classmethod
    def test_connection(cls, site_url: str, username: str, app_password: str) -> dict:
        """
        Calls GET /wp-json/wp/v2/users/me to verify credentials.
        Returns { "ok": True, "display_name": str, "site_url": str }
        or raises ValueError with a human-readable message.
        """
        url = cls._base_url(site_url) + "/users/me"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": cls._auth_header(username, app_password),
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {
                    "ok": True,
                    "display_name": data.get("name", username),
                    "site_url": site_url.rstrip("/"),
                }
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise ValueError(
                    "Wrong username or application password. "
                    "Make sure you're using an Application Password, not your login password."
                )
            if e.code == 404:
                raise ValueError(
                    f"WordPress REST API not found at {site_url}. "
                    "Check the site URL and make sure the REST API is enabled."
                )
            raise ValueError(f"WordPress returned HTTP {e.code}.")
        except urllib.error.URLError as e:
            raise ValueError(
                f"Could not reach {site_url}. Check the URL and your internet connection. ({e.reason})"
            )

    @classmethod
    def publish_post(
        cls,
        site_url: str,
        username: str,
        app_password: str,
        title: str,
        content_html: str,
        excerpt: str = "",
        tags: list = None,
        featured_media_id: int = None,
        categories: list = None,
        status: str = "publish",
        scheduled_at: datetime | None = None,
    ) -> dict:
        """
        Creates a WordPress post via POST /wp-json/wp/v2/posts.
        Returns { "post_id": int, "url": str }.
        """
        url = cls._base_url(site_url) + "/posts"

        payload = {
            "title":   title,
            "content": content_html,
            "excerpt": excerpt,
            "status":  status,
        }
        if scheduled_at is not None:
            utc_time = scheduled_at.astimezone(timezone.utc) if scheduled_at.tzinfo else scheduled_at.replace(tzinfo=timezone.utc)
            payload["date_gmt"] = utc_time.strftime("%Y-%m-%dT%H:%M:%S")
        if tags:
            payload["tags"] = tags
        if categories:
            payload["categories"] = categories
        if featured_media_id:
            payload["featured_media"] = featured_media_id

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Authorization":  cls._auth_header(username, app_password),
                "Content-Type":   "application/json",
                "Accept":         "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return {
                    "post_id": result.get("id"),
                    "url":     result.get("link", ""),
                    "status":  result.get("status", status),
                }
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")
            raise ValueError(f"WordPress publish failed (HTTP {e.code}): {body[:200]}")
        except urllib.error.URLError as e:
            raise ValueError(f"Could not reach WordPress: {e.reason}")

    @classmethod
    def get_post(cls, site_url: str, username: str, app_password: str, post_id: str | int) -> dict:
        url = f"{cls._base_url(site_url)}/posts/{urllib.parse.quote(str(post_id))}?context=edit"
        req = urllib.request.Request(url, headers={
            "Authorization": cls._auth_header(username, app_password),
            "Accept": "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")
            raise ValueError(f"WordPress post lookup failed (HTTP {e.code}): {body[:200]}")
        except urllib.error.URLError as e:
            raise ValueError(f"Could not reach WordPress: {e.reason}")

    @classmethod
    def update_post(cls, site_url: str, username: str, app_password: str, post_id: str | int,
                    *, status: str | None = None, scheduled_at: datetime | None = None) -> dict:
        payload = {}
        if status:
            payload["status"] = status
        if scheduled_at is not None:
            utc_time = scheduled_at.astimezone(timezone.utc) if scheduled_at.tzinfo else scheduled_at.replace(tzinfo=timezone.utc)
            payload["date_gmt"] = utc_time.strftime("%Y-%m-%dT%H:%M:%S")
            payload["status"] = "future"
        url = f"{cls._base_url(site_url)}/posts/{urllib.parse.quote(str(post_id))}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": cls._auth_header(username, app_password),
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")
            raise ValueError(f"WordPress post update failed (HTTP {e.code}): {body[:200]}")
        except urllib.error.URLError as e:
            raise ValueError(f"Could not reach WordPress: {e.reason}")

    @classmethod
    def upload_media(
        cls,
        site_url: str,
        username: str,
        app_password: str,
        file_path,
        filename: str = "cover.png",
        mime_type: str = "image/png",
    ) -> dict:
        """
        Uploads an image to POST /wp-json/wp/v2/media so it can be used as
        a post's featured image. Returns { "id": int, "url": str } or
        raises ValueError on failure — callers should treat a failed
        upload as non-fatal and publish without a featured image rather
        than blocking the whole post.
        """
        url = cls._base_url(site_url) + "/media"

        with open(file_path, "rb") as f:
            file_bytes = f.read()

        req = urllib.request.Request(
            url,
            data=file_bytes,
            headers={
                "Authorization":       cls._auth_header(username, app_password),
                "Content-Type":        mime_type,
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Accept":              "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return {
                    "id":  result.get("id"),
                    "url": result.get("source_url", ""),
                }
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")
            raise ValueError(f"WordPress media upload failed (HTTP {e.code}): {body[:200]}")
        except urllib.error.URLError as e:
            raise ValueError(f"Could not reach WordPress: {e.reason}")

    @classmethod
    def resolve_tags(
        cls,
        site_url: str,
        username: str,
        app_password: str,
        tag_names: list,
    ) -> list:
        """
        WordPress's /posts endpoint takes tag *term IDs*, not names. For
        each tag name this looks it up via GET /wp-json/wp/v2/tags?search=,
        creating it via POST if it doesn't exist yet. Best-effort — a tag
        that fails to resolve is skipped rather than failing the publish.
        """
        auth_header = cls._auth_header(username, app_password)
        tags_url = cls._base_url(site_url) + "/tags"
        ids = []

        for name in tag_names:
            name = (name or "").strip()
            if not name:
                continue
            try:
                search_url = f"{tags_url}?search={urllib.parse.quote(name)}"
                req = urllib.request.Request(
                    search_url,
                    headers={"Authorization": auth_header, "Accept": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    results = json.loads(resp.read().decode("utf-8"))

                exact = next((t for t in results if t.get("name", "").lower() == name.lower()), None)
                if exact:
                    ids.append(exact["id"])
                    continue

                create_req = urllib.request.Request(
                    tags_url,
                    data=json.dumps({"name": name}).encode("utf-8"),
                    headers={
                        "Authorization": auth_header,
                        "Content-Type":  "application/json",
                        "Accept":        "application/json",
                    },
                    method="POST",
                )
                with urllib.request.urlopen(create_req, timeout=15) as resp:
                    created = json.loads(resp.read().decode("utf-8"))
                    if created.get("id"):
                        ids.append(created["id"])
            except Exception as e:
                print(f"[WordPressService] Could not resolve tag '{name}': {e} — skipping.")
                continue

        return ids

    @classmethod
    def resolve_categories(cls, site_url: str, username: str, app_password: str, category_names: list) -> list:
        """Resolve existing WordPress category names to term IDs without changing the site taxonomy."""
        auth_header = cls._auth_header(username, app_password)
        categories_url = cls._base_url(site_url) + "/categories"
        ids = []
        for name in category_names:
            name = (name or "").strip()
            if not name:
                continue
            try:
                request = urllib.request.Request(
                    f"{categories_url}?search={urllib.parse.quote(name)}",
                    headers={"Authorization": auth_header, "Accept": "application/json"},
                )
                with urllib.request.urlopen(request, timeout=15) as response:
                    results = json.loads(response.read().decode("utf-8"))
                exact = next((item for item in results if item.get("name", "").casefold() == name.casefold()), None)
                if exact:
                    ids.append(exact["id"])
            except Exception as exc:
                print(f"[WordPressService] Could not resolve category '{name}': {exc} — skipping.")
        return ids
