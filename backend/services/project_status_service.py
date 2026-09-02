from config.database import SessionLocal
from models.db_models import Project


class ProjectStatusService:

    @staticmethod
    def update(
        project_id: str,
        status: str,
        current_step: str,
        progress: int,
    ):
        db = SessionLocal()
        try:
            project = db.query(Project).filter(Project.id == project_id).first()
            if project:
                project.status = status
                project.current_step = current_step
                project.progress = progress
                db.commit()
        finally:
            db.close()

    @staticmethod
    def mark_completed(project_id: str):
        ProjectStatusService.update(
            project_id=project_id,
            status="completed",
            current_step="completed",
            progress=100,
        )

    @staticmethod
    def mark_published(project_id: str):
        """
        Distinct from mark_completed — used when a publish actually went
        out to at least one platform, so the frontend's Moment-3 "Published
        successfully" screen (which checks for status == "published") has
        something to trigger on. A project that finished generating but
        skipped publishing (no platform connected) stays "completed".
        """
        ProjectStatusService.update(
            project_id=project_id,
            status="published",
            current_step="completed",
            progress=100,
        )

    @staticmethod
    def mark_failed(project_id: str):
        ProjectStatusService.update(
            project_id=project_id,
            status="failed",
            current_step="failed",
            progress=0,
        )

    @staticmethod
    def mark_stage_failed(project_id: str, stage: str, message: str = ""):
        """
        Mark a single stage as failed WITHOUT killing the whole project.
        Status 'stage_failed' is distinct from 'failed' (whole-project hard
        fail) so the frontend can offer a 'Regenerate this stage' action
        instead of treating the project as dead. Progress is preserved as-is
        (not reset to 0) since the pipeline can still resume from here.
        """
        db = SessionLocal()
        try:
            project = db.query(Project).filter(Project.id == project_id).first()
            current_progress = project.progress if project else 0
        finally:
            db.close()

        ProjectStatusService.update(
            project_id=project_id,
            status="stage_failed",
            current_step=stage,
            progress=current_progress,
        )
