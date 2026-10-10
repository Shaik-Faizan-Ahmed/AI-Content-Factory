from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from services.youtube_oauth_service import YouTubeOAuthService


class YouTubeUploadService:

    @staticmethod
    def upload(access_token: str, refresh_token: str, video_path: str, thumbnail_path: str, seo_data: dict, publish_at: str | None = None) -> str:
        creds = YouTubeOAuthService.refresh_credentials(access_token, refresh_token)
        yt = build("youtube", "v3", credentials=creds)

        title       = seo_data.get("title", "Nova Generated Video")
        description = seo_data.get("description", "")
        tags        = seo_data.get("tags", [])
        category_id = str(seo_data.get("category_id") or "22")

        body = {
            "snippet": {
                "title":       title,
                "description": description,
                "tags":        tags,
                "categoryId":  category_id,
            },
            "status": ({
                "privacyStatus": "private",
                "publishAt": publish_at,
            } if publish_at else {
                "privacyStatus": "public",
            }),
        }

        media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
        request = yt.videos().insert(part="snippet,status", body=body, media_body=media)

        response = None
        while response is None:
            _, response = request.next_chunk()

        video_id = response.get("id", "")

        if thumbnail_path and video_id:
            try:
                thumb_media = MediaFileUpload(thumbnail_path, mimetype="image/png")
                yt.thumbnails().set(videoId=video_id, media_body=thumb_media).execute()
            except Exception as e:
                print(f"Thumbnail upload failed: {e}")

        playlist_id = str(seo_data.get("playlist_id") or "").strip()
        if playlist_id and video_id:
            try:
                yt.playlistItems().insert(
                    part="snippet",
                    body={"snippet": {"playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}},
                ).execute()
            except Exception as e:
                print(f"YouTube playlist assignment failed: {e}")

        return f"https://www.youtube.com/watch?v={video_id}"

    @staticmethod
    def get_status(access_token: str, refresh_token: str, video_id: str) -> dict | None:
        creds = YouTubeOAuthService.refresh_credentials(access_token, refresh_token)
        yt = build("youtube", "v3", credentials=creds)
        result = yt.videos().list(part="status,snippet", id=video_id).execute()
        items = result.get("items") or []
        if not items:
            return None
        return {**items[0].get("status", {}), "publishedAt": (items[0].get("snippet") or {}).get("publishedAt")}

    @staticmethod
    def reschedule(access_token: str, refresh_token: str, video_id: str, publish_at: str | None) -> None:
        creds = YouTubeOAuthService.refresh_credentials(access_token, refresh_token)
        yt = build("youtube", "v3", credentials=creds)
        status = {"privacyStatus": "private"}
        if publish_at:
            status["publishAt"] = publish_at
        yt.videos().update(
            part="status",
            body={"id": video_id, "status": status},
        ).execute()
