from datetime import datetime
import json
from config.database import SessionLocal
from models.db_models import Project


class ProjectRegistryService:

    @classmethod
    def register_project(
        cls,
        project_id: str,
        topic: str,
        status: str = "queued",
        video_type: str = "",
        duration: int = None,
        user_id: str = None,
        formats: list = None,
    ):
        db = SessionLocal()
        try:
            project = Project(
                id=project_id,
                user_id=user_id or "",
                topic=topic,
                status=status,
                current_step="queued",
                progress=0,
                thumbnail_url="",
                video_type=video_type or "",
                duration=duration or 60,
                formats=json.dumps(formats or ["video"]),
                created_at=datetime.utcnow(),
            )
            db.add(project)
            db.commit()
        finally:
            db.close()

    @classmethod
    def update_project(cls, project_id: str, fields: dict):
        db = SessionLocal()
        try:
            project = db.query(Project).filter(Project.id == project_id).first()
            if project:
                for key, value in fields.items():
                    if hasattr(project, key):
                        setattr(project, key, value)
                db.commit()
        finally:
            db.close()

    @classmethod
    def get_all_projects(cls, user_id: str = None):
        db = SessionLocal()
        try:
            query = db.query(Project)
            if user_id:
                query = query.filter(Project.user_id == user_id)
            projects = query.order_by(Project.created_at.desc()).all()
            return [cls._to_dict(p) for p in projects]
        finally:
            db.close()

    @classmethod
    def get_project(cls, project_id: str, user_id: str = None):
        db = SessionLocal()
        try:
            query = db.query(Project).filter(Project.id == project_id)
            if user_id:
                query = query.filter(Project.user_id == user_id)
            project = query.first()
            return cls._to_dict(project) if project else None
        finally:
            db.close()

    @classmethod
    def delete_project(cls, project_id: str, user_id: str = None):
        db = SessionLocal()
        try:
            query = db.query(Project).filter(Project.id == project_id)
            if user_id:
                query = query.filter(Project.user_id == user_id)
            project = query.first()
            if not project:
                return False
            db.delete(project)
            db.commit()
            return True
        finally:
            db.close()

    @staticmethod
    def _to_dict(project: Project) -> dict:
        try:
            formats = json.loads(project.formats) if project.formats else ["video"]
        except (TypeError, ValueError):
            formats = ["video"]
        return {
            "project_id":    project.id,
            "user_id":       project.user_id,
            "topic":         project.topic,
            "status":        project.status,
            "current_step":  project.current_step,
            "progress":      project.progress,
            "thumbnail_url": project.thumbnail_url or "",
            "video_type":    project.video_type or "",
            "duration":      project.duration,
            "formats":       formats,
            "created_at":    project.created_at.isoformat() if project.created_at else "",
        }
