from dataclasses import dataclass, field
from uuid import uuid4
from typing import Optional


@dataclass
class ProjectState:

    project_id: str = field(default_factory=lambda: str(uuid4()))
    topic: str = ""
    video_type: str = "educational"
    duration: int = 60
    voice: str = "narrator"
    style: str = "documentary"
    language: str = "english"
    mode: str = "review"
    user_id: str = ""
    publish_platforms: list = field(default_factory=lambda: ["youtube"])
    custom_script: Optional[str] = None
    ai_model: str = "cloud_ai"
    image_source: str = "ai"
    subtitles: bool = True
    aspect_ratio: str = "16:9"
    status: str = "queued"
    current_step: str = "queued"
    progress: int = 0
    research: str = ""
    sources: list = field(default_factory=list)
    evidence_chunks: list = field(default_factory=list)
    research_warnings: list = field(default_factory=list)
    content_intent_graph: dict = field(default_factory=dict)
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
    # Per-format settings passed through from /generate
    # podcast_settings: {num_hosts, host_voices, duration, conversation_style, custom_script}
    podcast_settings: Optional[dict] = None
    blog_settings: Optional[dict] = None
    social_posts_settings: Optional[dict] = None
    brand_profile: dict = field(default_factory=dict)
    include_brand_opening: bool = True
    include_brand_closing: bool = True
    defer_publishing: bool = False
