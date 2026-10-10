from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BlogTrackState:
    """
    State for the blog format track. Seeded once from the shared project
    stage (topic, research, sources, content_intent_graph) at fan-out time,
    then evolves independently of the video track from that point on.
    """

    project_id: str = ""
    topic: str = ""
    language: str = "english"
    mode: str = "review"
    defer_publishing: bool = False
    user_id: str = ""
    ai_model: str = "cloud_ai"
    blog_settings: dict = field(default_factory=dict)
    brand_profile: dict = field(default_factory=dict)
    research: str = ""
    sources: list = field(default_factory=list)
    content_intent_graph: dict = field(default_factory=dict)
    status: str = "queued"
    current_step: str = "queued"
    progress: int = 0
    blog_content: dict = field(default_factory=dict)
    seo: dict = field(default_factory=dict)
    cover_image_path: str = ""
    cover_image_attribution: dict = field(default_factory=dict)
    publish_data: dict = field(default_factory=dict)
    last_error: Optional[dict] = None
