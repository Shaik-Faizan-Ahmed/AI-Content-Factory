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

    @staticmethod
    def sync_from_tracks(project_id: str):
        """
        Roll format-track statuses up into the parent Project row.

        The Project row's status/progress is written only by the video
        pipeline. A project with NO video track (podcast-only, blog-only,
        etc.) therefore sat at 'tracks_running' forever, which the Projects
        page renders as 'Generating' even after every track had finished.

        Projects that include video are left alone: for them the Project
        row *is* the video track's status, and rolling other tracks into it
        would clobber that. Returns the resulting status dict, or None when
        this project isn't rolled up (it has a video track, or no tracks).
        """
        import json
        from models.db_models import FormatTrack

        db = SessionLocal()
        try:
            project = db.query(Project).filter(Project.id == project_id).first()
            if not project:
                return None

            try:
                formats = json.loads(project.formats) if project.formats else ["video"]
            except (TypeError, ValueError):
                formats = ["video"]
            if "video" in formats:
                return None

            tracks = db.query(FormatTrack).filter(FormatTrack.project_id == project_id).all()
            if not tracks:
                return None

            statuses = [t.status for t in tracks]
            done = {"completed", "published"}

            if "failed" in statuses:
                status, step = "failed", "failed"
            elif "stage_failed" in statuses:
                status = "stage_failed"
                step = next((t.current_step for t in tracks if t.status == "stage_failed"), "stage_failed")
            elif all(s in done for s in statuses):
                status = "published" if "published" in statuses else "completed"
                step = "completed"
            elif all(s in done or s == "awaiting_publish" for s in statuses):
                status, step = "awaiting_publish", "awaiting_publish"
            elif "awaiting_review" in statuses:
                status, step = "awaiting_review", "awaiting_review"
            else:
                status, step = "tracks_running", "tracks_running"

            if status in done:
                progress = 100
            else:
                progress = int(sum((t.progress or 0) for t in tracks) / len(tracks))

            if (project.status, project.current_step, project.progress) != (status, step, progress):
                project.status = status
                project.current_step = step
                project.progress = progress
                db.commit()
            return {"status": status, "current_step": step, "progress": progress}
        finally:
            db.close()
