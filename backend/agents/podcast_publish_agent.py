from models.podcast_track_state import PodcastTrackState
from services.podcast_publish_service import PodcastPublishService
from services.format_track_service import FormatTrackService


class PodcastPublishAgent:

    def run(self, state: PodcastTrackState) -> PodcastTrackState:
        FormatTrackService.update(
            project_id=state.project_id,
            format="podcast",
            status="publishing",
            current_step="podcast_publishing",
            progress=98,
        )

        print(f"[PodcastPublishAgent] Publishing podcast episode for: {state.topic}")

        state.publish_data = PodcastPublishService.publish(state)

        return state
