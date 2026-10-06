from models.podcast_track_state import PodcastTrackState
from services.podcast_script_service import PodcastScriptService
from services.format_track_service import FormatTrackService


class PodcastScriptAgent:

    def run(self, state: PodcastTrackState) -> PodcastTrackState:
        FormatTrackService.update(
            project_id=state.project_id,
            format="podcast",
            status="writing_script",
            current_step="podcast_script",
            progress=40,
        )

        print(f"[PodcastScriptAgent] Writing dialogue script for: {state.topic}")

        state.script = PodcastScriptService.build(
            topic=state.topic,
            cig=state.content_intent_graph,
            research=state.research,
            duration=state.duration,
            ai_model=state.ai_model,
            language=state.language,
        )

        # Generate episode title and description from CIG
        cig = state.content_intent_graph
        state.episode_title = (
            cig.get("title")
            or cig.get("hook", "")[:80]
            or state.topic.title()
        )
        state.episode_description = (
            cig.get("summary")
            or f"An in-depth conversation about {state.topic}."
        )

        print(
            f"[PodcastScriptAgent] Script ready — "
            f"{len(state.script)} turns, "
            f"title: {state.episode_title[:60]}"
        )
        return state
