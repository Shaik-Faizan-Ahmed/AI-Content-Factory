from models.project_state import (
    ProjectState
)

from services.gemini_service import (
    GeminiService
)

from services.json_service import (
    JsonService
)

from services.scene_plan_validator import (
    ScenePlanValidator
)

from services.project_state_service import (
    ProjectStateService
)

from services.project_status_service import (
    ProjectStatusService
)

class ScenePlannerAgent:

    def __init__(self):

        self.gemini = (
            GeminiService()
        )

    def run(
        self,
        state: ProjectState
    ) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="planning_scenes",
            current_step="scene_planning",
            progress=30
        )

        prompt = f"""
You are a scene planning expert.

Convert the script into JSON.

For each scene return:

scene_number
duration
narration
visual_description

Rules:

- duration in seconds
- visual_description should describe
  what image should be shown

Return ONLY valid JSON.

Script:

{state.script}
"""

        response = (
            self.gemini.generate(
                prompt
            )
        )

        parsed = (
            JsonService.parse_json(
                response
            )
        )

        if isinstance(parsed, dict):
            for key in ("scenes", "scene_plan", "data"):
                if key in parsed and isinstance(parsed[key], list):
                    parsed = parsed[key]
                    break

        state.scene_plan = parsed

        ScenePlanValidator.validate(
            state.scene_plan
        )

        ProjectStateService.save_scene_plan(
            state.project_id,
            state.scene_plan
        )
        return state
