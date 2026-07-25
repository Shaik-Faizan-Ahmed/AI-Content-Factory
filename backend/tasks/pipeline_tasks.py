from dataclasses import asdict

from config.celery_app import celery_app
from models.project_state import ProjectState
from workflows.content_workflow import ContentWorkflow
from services.project_full_state_service import ProjectFullStateService
from services.continue_flag_service import ContinueFlagService

VALID_STATE_FIELDS = set(ProjectState.__dataclass_fields__.keys())


def _state_from_dict(data: dict) -> ProjectState:
    filtered = {k: v for k, v in data.items() if k in VALID_STATE_FIELDS}
    return ProjectState(**filtered)


@celery_app.task(name="pipeline.run", bind=True, max_retries=0)
def run_pipeline_task(self, state_dict: dict):
    state = _state_from_dict(state_dict)
    workflow = ContentWorkflow()
    result_state = workflow.run(state)
    return asdict(result_state)


@celery_app.task(name="pipeline.regenerate_stage", bind=True, max_retries=0)
def regenerate_stage_task(self, state_dict: dict, stage: str):
    state = _state_from_dict(state_dict)
    workflow = ContentWorkflow()
    try:
        state = workflow.run_single_stage(state, stage)
        ProjectFullStateService.save(state)
        ContinueFlagService.set_flag(state.project_id, stage)
        return {"status": "ok", "stage": stage}
    except Exception as e:
        return {"status": "error", "stage": stage, "message": str(e)}
