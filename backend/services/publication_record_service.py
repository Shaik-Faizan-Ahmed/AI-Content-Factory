from datetime import datetime, timezone
import uuid

from sqlalchemy import func

from config.database import SessionLocal
from models.db_models import Project, PublicationRecord


def as_utc_naive(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def as_utc_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


class PublicationRecordService:
    """Database source of truth for scheduled and completed publications."""

    @staticmethod
    def create_scheduling(*, user_id, project_id, fmt, platform, title, thumbnail_url, scheduled_at, timezone_name):
        db = SessionLocal()
        try:
            conflict = db.query(PublicationRecord).filter(
                PublicationRecord.user_id == user_id,
                PublicationRecord.project_id == project_id,
                PublicationRecord.format == fmt,
                PublicationRecord.platform == platform,
                PublicationRecord.status.in_(["scheduling", "scheduled", "published", "rescheduling"]),
            ).first()
            if conflict:
                raise ValueError("This format is already scheduled or published for this project.")
            record = PublicationRecord(
                id=str(uuid.uuid4()), user_id=user_id, project_id=project_id,
                format=fmt, platform=platform, title=title or "Untitled publication",
                thumbnail_url=thumbnail_url or None, status="scheduling",
                scheduled_at=as_utc_naive(scheduled_at), timezone=timezone_name or "UTC",
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return record.id
        finally:
            db.close()

    @staticmethod
    def record_published(*, user_id, project_id, fmt, platform, title, url, external_id=None, thumbnail_url="", published_at=None):
        if not url:
            return None
        db = SessionLocal()
        try:
            existing = db.query(PublicationRecord).filter(
                PublicationRecord.user_id == user_id,
                PublicationRecord.platform == platform,
                PublicationRecord.external_url == url,
            ).first()
            if existing:
                return existing.id
            record = PublicationRecord(
                id=str(uuid.uuid4()), user_id=user_id, project_id=project_id,
                format=fmt, platform=platform, title=title or "Untitled publication",
                thumbnail_url=thumbnail_url or None, status="published",
                published_at=as_utc_naive(published_at or datetime.now(timezone.utc)),
                external_id=str(external_id) if external_id else None,
                external_url=url, timezone="UTC",
            )
            db.add(record)
            db.commit()
            return record.id
        finally:
            db.close()

    @staticmethod
    def get(record_id: str):
        db = SessionLocal()
        try:
            return db.query(PublicationRecord).filter(PublicationRecord.id == record_id).first()
        finally:
            db.close()

    @staticmethod
    def get_owned(record_id: str, user_id: str):
        db = SessionLocal()
        try:
            row = db.query(PublicationRecord).filter(
                PublicationRecord.id == record_id,
                PublicationRecord.user_id == user_id,
            ).first()
            if not row:
                return None
            return PublicationRecordService._serialize(row, row.project.topic if row.project else "")
        finally:
            db.close()

    @staticmethod
    def update(record_id: str, **fields):
        db = SessionLocal()
        try:
            row = db.query(PublicationRecord).filter(PublicationRecord.id == record_id).first()
            if not row:
                return None
            for key, value in fields.items():
                if hasattr(row, key):
                    if key in {"scheduled_at", "published_at", "checked_at"}:
                        value = as_utc_naive(value)
                    setattr(row, key, value)
            row.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(row)
            return PublicationRecordService._serialize(row, row.project.topic if row.project else "")
        finally:
            db.close()

    @staticmethod
    def list_for_user(*, user_id, start, end, status="all", fmt="all", platform="all"):
        db = SessionLocal()
        try:
            event_time = func.coalesce(PublicationRecord.published_at, PublicationRecord.scheduled_at)
            query = db.query(PublicationRecord, Project.topic).join(
                Project, Project.id == PublicationRecord.project_id,
            ).filter(
                PublicationRecord.user_id == user_id,
                event_time >= as_utc_naive(start),
                event_time < as_utc_naive(end),
            )
            if status != "all":
                query = query.filter(PublicationRecord.status == status)
            if fmt != "all":
                query = query.filter(PublicationRecord.format == fmt)
            if platform != "all":
                query = query.filter(PublicationRecord.platform == platform)
            query = query.order_by(event_time.asc())
            return [PublicationRecordService._serialize(row, topic) for row, topic in query.all()]
        finally:
            db.close()

    @staticmethod
    def due_for_refresh(user_id: str, before: datetime, checked_before: datetime, project_id: str | None = None):
        db = SessionLocal()
        try:
            query = db.query(PublicationRecord).filter(
                PublicationRecord.user_id == user_id,
                PublicationRecord.status == "scheduled",
                PublicationRecord.scheduled_at <= as_utc_naive(before),
                (PublicationRecord.checked_at.is_(None) | (PublicationRecord.checked_at <= as_utc_naive(checked_before))),
            )
            if project_id:
                query = query.filter(PublicationRecord.project_id == project_id)
            return [row.id for row in query.all()]
        finally:
            db.close()

    @staticmethod
    def published_for_project(user_id: str, project_id: str):
        db = SessionLocal()
        try:
            return [row.id for row in db.query(PublicationRecord).filter(
                PublicationRecord.user_id == user_id,
                PublicationRecord.project_id == project_id,
                PublicationRecord.status == "published",
            ).all()]
        finally:
            db.close()

    @staticmethod
    def _serialize(row, topic=""):
        event_at = row.published_at or row.scheduled_at
        return {
            "id": row.id,
            "project_id": row.project_id,
            "project_topic": topic,
            "format": row.format,
            "platform": row.platform,
            "title": row.title,
            "thumbnail_url": row.thumbnail_url or "",
            "status": row.status,
            "scheduled_at": as_utc_iso(row.scheduled_at),
            "published_at": as_utc_iso(row.published_at),
            "event_at": as_utc_iso(event_at),
            "timezone": row.timezone,
            "external_id": row.external_id,
            "external_url": row.external_url,
            "last_error": row.last_error,
            "checked_at": as_utc_iso(row.checked_at),
        }
