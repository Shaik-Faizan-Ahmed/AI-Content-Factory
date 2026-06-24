from models.project_state import ProjectState
from services.ai_service import AIService
from services.project_status_service import ProjectStatusService


class ResearchAgent:

    def run(self, state: ProjectState) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="researching",
            current_step="research",
            progress=10
        )

        ai = AIService(state.ai_model)

        prompt = f"""
You are a research analyst.

Research:

{state.topic}

Return:

1. Key Concepts
2. Important Facts
3. Timeline
4. Sources
"""

        state.research = ai.generate(prompt)
        return state
