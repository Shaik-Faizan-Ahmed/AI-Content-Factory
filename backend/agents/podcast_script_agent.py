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

        host_summary = (
            f"solo ({state.host_voices[0]})" if state.num_hosts == 1
            else f"{state.num_hosts} hosts ({', '.join(state.host_voices)})"
        )
        print(
            f"[PodcastScriptAgent] Writing dialogue script for: {state.topic} "
            f"| {host_summary} | style: {state.conversation_style} | {state.duration}s"
        )

        script = PodcastScriptService.build(
            topic=state.topic,
            cig=state.content_intent_graph,
            research=state.research,
            duration=state.duration,
            num_hosts=state.num_hosts,
            host_voices=state.host_voices,
            conversation_style=state.conversation_style,
            ai_model=state.ai_model,
            language=state.language,
            custom_script=state.custom_script,
        )

        if not script:
            raise ValueError(
                f"PodcastScriptAgent: script came back empty after all parse strategies. "
                f"Topic: '{state.topic}', style: '{state.conversation_style}'. "
                f"Check Celery logs for raw LLM output."
            )

        state.script = script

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
            f"[PodcastScriptAgent] Script ready — {len(state.script)} turns, "
            f"title: {state.episode_title[:60]}"
        )
        return state
