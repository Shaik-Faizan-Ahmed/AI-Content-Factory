from dataclasses import dataclass, field
from uuid import uuid4
from typing import Optional


@dataclass
class SocialTrackState:
    """
    State for the Social format track — a YT-Shorts/Reels-style vertical
    clip. Deliberately shaped like ProjectState because it reuses the exact
    same Video agents (Script, ScenePlanner, Image, Voice, Subtitle, Video,
    Thumbnail, SEO, Publish) completely unmodified — those agents only read
    and write attributes by name, so anything with the same attribute names
    works as a drop-in replacement for ProjectState.

    Two project-id fields matter here:
    - project_id: a namespaced id (`{parent_project_id}__social`) the reused
      agents use internally for their own storage paths (StorageService.*
      _path(state.project_id)) and their own ProjectStatusService calls.
      Namespacing it keeps Social's generated files from colliding with the
      real Video track's files when both run on the same real project, and
      makes the agents' internal ProjectStatusService.update() calls
      harmless no-ops (no Project row exists with this id) instead of
      stomping on the real Video track's DB status row.
    - parent_project_id: the real project's id. Used for everything this
      track's own workflow/routes talk to (FormatTrackService,
      ContinueFlagService, SocialFullStateService) so the API layer — which
      only ever knows the real project id — can find and control this track.
    """

    project_id: str = field(default_factory=lambda: str(uuid4()))
    parent_project_id: str = ""

    topic: str = ""
    video_type: str = "educational"
    duration: int = 30                 # forced short — Shorts/Reels length
    voice: str = "narrator"
    style: str = "documentary"
    language: str = "english"
    mode: str = "review"
    defer_publishing: bool = False
    user_id: str = ""
    publish_platforms: list = field(default_factory=lambda: ["youtube"])
    custom_script: Optional[str] = None
    ai_model: str = "cloud_ai"
    image_source: str = "ai"
    subtitles: bool = True
    aspect_ratio: str = "9:16"         # forced vertical
    caption_style: str = "centered"    # forced bold, centered captions
    status: str = "queued"
    current_step: str = "queued"
    progress: int = 0
    research: str = ""
    sources: list = field(default_factory=list)
    content_intent_graph: dict = field(default_factory=dict)
    brand_profile: dict = field(default_factory=dict)
    script: str = ""
    scene_plan: list = field(default_factory=list)
    image_paths: list = field(default_factory=list)
    audio_path: str = ""
    subtitle_path: str = ""
    video_path: str = ""
    thumbnail_paths: list = field(default_factory=list)
    seo_data: dict = field(default_factory=dict)
    publish_data: dict = field(default_factory=dict)
    last_error: Optional[dict] = None
