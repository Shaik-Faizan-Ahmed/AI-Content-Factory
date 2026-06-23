from dataclasses import dataclass, field
from uuid import uuid4
from typing import Optional


@dataclass
class ProjectState:

    project_id: str = field(
        default_factory=lambda: str(uuid4())
    )

    topic: str = ""

    video_type: str = "educational"

    duration: int = 60

    voice: str = "narrator"

    style: str = "documentary"

    language: str = "english"

    mode: str = "review"

    user_id: str = ""

    publish_platforms: list = field(
        default_factory=lambda: ["youtube"]
    )

    custom_script: Optional[str] = None

    scene_count: Optional[int] = None

    status: str = "queued"

    current_step: str = "queued"

    progress: int = 0

    research: str = ""

    script: str = ""

    scene_plan: list = field(
        default_factory=list
    )

    image_paths: list = field(
        default_factory=list
    )

    audio_path: str = ""

    subtitle_path: str = ""

    video_path: str = ""

    thumbnail_paths: list = field(
        default_factory=list
    )

    seo_data: dict = field(
        default_factory=dict
    )

    publish_data: dict = field(
        default_factory=dict
    )
