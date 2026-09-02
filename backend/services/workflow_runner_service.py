from dataclasses import asdict

from tasks.pipeline_tasks import run_project_task


class WorkflowRunnerService:

    @staticmethod
    def start(state, formats: list = None):
        formats = formats or ["video"]
        run_project_task.delay(asdict(state), formats)
