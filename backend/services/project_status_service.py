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
    def mark_failed(project_id: str):
        ProjectStatusService.update(
            project_id=project_id,
            status="failed",
            current_step="failed",
            progress=0,
        )
