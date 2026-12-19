from models.project_state import ProjectState
from services.content_intent_graph_service import ContentIntentGraphService
from services.project_status_service import ProjectStatusService


class CIGAgent:

    def run(self, state: ProjectState) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="building_content_graph",
            current_step="content_intent_graph",
            progress=15,
        )

        print(f"[CIGAgent] Building Content Intent Graph for: {state.topic}")

        cig = ContentIntentGraphService.build(
            topic=state.topic,
            research=state.research,
            sources=state.sources,
            ai_model=state.ai_model,
            language=state.language,
            evidence_chunks=state.evidence_chunks,
            retrieval_warnings=state.research_warnings,
        )

        state.content_intent_graph = cig
        state.research_warnings = list(dict.fromkeys(
            (state.research_warnings or []) + (cig.get("grounding_warnings") or [])
        ))

        ProjectStatusService.update(
            project_id=state.project_id,
            status="building_content_graph",
            current_step="content_intent_graph",
            progress=18,
        )

        print(
            f"[CIGAgent] CIG built — "
            f"{len(cig.get('key_points', []))} key points, "
            f"{len(cig.get('narrative', []))} narrative sections, "
            f"grounding: {cig.get('grounding_status', 'unknown')}, "
            f"hook: {cig.get('hook', '')[:60]}..."
        )

        return state
