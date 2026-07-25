from dataclasses import asdict

from tasks.pipeline_tasks import run_pipeline_task


class WorkflowRunnerService:

    @staticmethod
    def start(state):
        run_pipeline_task.delay(asdict(state))
