from models.project_state import (
    ProjectState
)

from services.project_status_service import (
    ProjectStatusService
)

from services.seo_service import (
    SEOService
)


class SEOAgent:

    def run(
        self,
        state: ProjectState
    ) -> ProjectState:

        # Podcast has its own FormatTrack status; do not leave the parent
        # project row showing "generating SEO" after this reused agent runs.
        if getattr(state, "video_type", None) != "podcast":
            ProjectStatusService.update(
                project_id=state.project_id,
                status="generating_seo",
                current_step="seo_generation",
                progress=95
            )

        state.seo_data = (
            SEOService.generate(
                state
            )
        )

        return state
