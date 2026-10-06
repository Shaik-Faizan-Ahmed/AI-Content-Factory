"""
PodcastPublishService
---------------------
Currently supports:
  - Download (always available — saves MP3 path to publish_data)
  - Spotify for Podcasters (if credentials configured — future)

For now the primary deliverable is a local MP3 file the user can
download from the Project Details page.  Spotify / RSS feed integration
is scaffolded here but not yet active.
"""

from pathlib import Path


class PodcastPublishService:

    @staticmethod
    def publish(state) -> dict:
        """
        Returns publish_data dict.
        Always includes the MP3 path for download.
        """
        publish_data: dict = {"platforms": {}}

        mp3_path = state.audio_path
        if mp3_path and Path(mp3_path).exists():
            publish_data["mp3_path"] = mp3_path
            publish_data["platforms"]["download"] = mp3_path
            print(f"[PodcastPublishService] MP3 ready for download: {mp3_path}")
        else:
            print(f"[PodcastPublishService] Warning — MP3 not found at: {mp3_path}")

        # ── Spotify scaffold (not yet active) ─────────────────────────────
        # spotify_token = SpotifyService.get_token(state.user_id)
        # if spotify_token:
        #     url = SpotifyService.upload_episode(
        #         token=spotify_token,
        #         mp3_path=mp3_path,
        #         title=state.episode_title,
        #         description=state.episode_description,
        #     )
        #     publish_data["platforms"]["spotify"] = url

        return publish_data
