from sqlalchemy import Column, String, DateTime, Text, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from config.database import Base


class User(Base):
    __tablename__ = "users"

    id            = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email         = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    name          = Column(String(255), nullable=True)
    created_at    = Column(DateTime, default=datetime.utcnow)

    projects             = relationship("Project", back_populates="user", cascade="all, delete-orphan")
    platform_connections = relationship("PlatformConnection", back_populates="user", cascade="all, delete-orphan")


class BrandProfile(Base):
    __tablename__ = "brand_profiles"

    id         = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id    = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    profile_json = Column(Text, nullable=False, default="{}")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Project(Base):
    __tablename__ = "projects"

    id            = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id       = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    topic         = Column(Text, nullable=False)
    status        = Column(String(50), default="queued")
    current_step  = Column(String(50), default="queued")
    progress      = Column(Integer, default=0)
    thumbnail_url = Column(Text, default="")
    video_type    = Column(String(100), default="")
    duration      = Column(Integer, default=60)
    formats       = Column(Text, default='["video"]')
    created_at    = Column(DateTime, default=datetime.utcnow)

    user   = relationship("User", back_populates="projects")
    tracks = relationship("FormatTrack", back_populates="project", cascade="all, delete-orphan")
    publications = relationship("PublicationRecord", back_populates="project", cascade="all, delete-orphan")


class FormatTrack(Base):
    """
    One row per non-video format track on a project (video keeps using the
    Project row's own status/current_step/progress columns for backward
    compatibility — it predates the multi-format-track model). Each track
    runs its own independent pipeline after the shared research + Content
    Intent Graph stage completes on the parent Project.
    """
    __tablename__ = "format_tracks"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    project_id   = Column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    format       = Column(String(50), nullable=False)
    status       = Column(String(50), default="queued")
    current_step = Column(String(50), default="queued")
    progress     = Column(Integer, default=0)
    created_at   = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="tracks")


class PublicationRecord(Base):
    """One destination-specific publish event for Calendar history and scheduling."""
    __tablename__ = "publication_records"

    id             = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id        = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id     = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    format         = Column(String(50), nullable=False, index=True)
    platform       = Column(String(50), nullable=False, index=True)
    title          = Column(String(500), nullable=False, default="")
    thumbnail_url  = Column(Text, nullable=True)
    status         = Column(String(30), nullable=False, default="scheduling", index=True)
    scheduled_at   = Column(DateTime, nullable=True, index=True)  # UTC, stored naive for MySQL compatibility
    published_at   = Column(DateTime, nullable=True, index=True)
    timezone       = Column(String(100), nullable=False, default="UTC")
    external_id    = Column(String(255), nullable=True)
    external_url   = Column(Text, nullable=True)
    last_error     = Column(Text, nullable=True)
    checked_at     = Column(DateTime, nullable=True)
    created_at     = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at     = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    project = relationship("Project", back_populates="publications")


class PlatformConnection(Base):
    __tablename__ = "platform_connections"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    user_id       = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    platform      = Column(String(50), nullable=False)
    access_token  = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)
    expires_at    = Column(DateTime, nullable=True)
    channel_name  = Column(String(255), nullable=True)
    channel_id    = Column(String(255), nullable=True)

    user = relationship("User", back_populates="platform_connections")

