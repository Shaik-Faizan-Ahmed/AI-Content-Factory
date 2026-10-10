from config.database import SessionLocal
from models.db_models import FormatTrack


class FormatTrackService:
    """
    DB-backed status tracking for non-video format tracks (blog, etc.).
    Mirrors ProjectStatusService, but scoped to (project_id, format) instead
    of just project_id, since multiple tracks on the same project now run
    independent pipelines in parallel.
    """

    @staticmethod
    def create(project_id: str, format: str, user_id: str = "", status: str = "queued"):
        db = SessionLocal()
        try:
            existing = (
                db.query(FormatTrack)
                .filter(FormatTrack.project_id == project_id, FormatTrack.format == format)
                .first()
            )
            if existing:
                return
            track = FormatTrack(
                project_id=project_id,
                format=format,
                status=status,
                current_step="queued",
                progress=0,
            )
            db.add(track)
            db.commit()
        finally:
            db.close()

    @staticmethod
    def update(project_id: str, format: str, status: str, current_step: str, progress: int):
        db = SessionLocal()
        try:
            track = (
                db.query(FormatTrack)
                .filter(FormatTrack.project_id == project_id, FormatTrack.format == format)
                .first()
            )
            if track:
                track.status = status
                track.current_step = current_step
                track.progress = progress
                db.commit()
        finally:
            db.close()

        # Keep the parent Project row in step with its tracks (only affects
        # projects with no video track -- see sync_from_tracks). Never let a
        # roll-up problem interrupt the pipeline that called us.
        try:
            from services.project_status_service import ProjectStatusService
            ProjectStatusService.sync_from_tracks(project_id)
        except Exception as e:
            print(f"[FormatTrackService] Project status roll-up failed for {project_id}: {e}")

    @staticmethod
    def get(project_id: str, format: str):
        db = SessionLocal()
        try:
            track = (
                db.query(FormatTrack)
                .filter(FormatTrack.project_id == project_id, FormatTrack.format == format)
                .first()
            )
            return FormatTrackService._to_dict(track) if track else None
        finally:
            db.close()

    @staticmethod
    def get_all(project_id: str):
        db = SessionLocal()
        try:
            tracks = db.query(FormatTrack).filter(FormatTrack.project_id == project_id).all()
            return [FormatTrackService._to_dict(t) for t in tracks]
        finally:
            db.close()

    @staticmethod
    def mark_completed(project_id: str, format: str):
        FormatTrackService.update(
            project_id=project_id, format=format,
            status="completed", current_step="completed", progress=100,
        )

    @staticmethod
    def mark_published(project_id: str, format: str):
        """See ProjectStatusService.mark_published — same distinction, scoped to a track."""
        FormatTrackService.update(
            project_id=project_id, format=format,
            status="published", current_step="completed", progress=100,
        )

    @staticmethod
    def mark_failed(project_id: str, format: str):
        FormatTrackService.update(
            project_id=project_id, format=format,
            status="failed", current_step="failed", progress=0,
        )

    @staticmethod
    def mark_stage_failed(project_id: str, format: str, stage: str, message: str = ""):
        db = SessionLocal()
        try:
            track = (
                db.query(FormatTrack)
                .filter(FormatTrack.project_id == project_id, FormatTrack.format == format)
                .first()
            )
            current_progress = track.progress if track else 0
        finally:
            db.close()

        FormatTrackService.update(
            project_id=project_id, format=format,
            status="stage_failed", current_step=stage, progress=current_progress,
        )

    @staticmethod
    def _to_dict(track: FormatTrack) -> dict:
        return {
            "project_id":   track.project_id,
            "format":       track.format,
            "status":       track.status,
            "current_step": track.current_step,
            "progress":     track.progress,
            "created_at":   track.created_at.isoformat() if track.created_at else "",
        }
