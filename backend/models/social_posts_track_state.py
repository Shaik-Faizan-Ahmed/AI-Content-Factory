from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SocialPostsTrackState:
    """Copy-first social post track, separate from Shorts/Reels video state."""
    project_id: str = ""
    topic: str = ""
    language: str = "english"
    ai_model: str = "cloud_ai"
    user_id: str = ""
    research: str = ""
    sources: list = field(default_factory=list)
    content_intent_graph: dict = field(default_factory=dict)
    brand_profile: dict = field(default_factory=dict)
    settings: dict = field(default_factory=dict)
    status: str = "queued"
    current_step: str = "queued"
    progress: int = 0
    posts: list = field(default_factory=list)
    last_error: Optional[dict] = None
