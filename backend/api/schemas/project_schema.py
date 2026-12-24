from pydantic import BaseModel
from typing import Optional, List


class CreateProjectRequest(BaseModel):

    topic: str
    formats: List[str] = ["video"]
    video_type: str = "educational"
    duration: int = 60
    voice: str = "narrator"
    style: str = "documentary"
    language: str = "english"
    mode: str = "review"
    custom_script: Optional[str] = None
    ai_model: str = "cloud_ai"
    image_source: str = "ai"
    subtitles: bool = True
    aspect_ratio: str = "16:9"
    # Podcast-specific settings — only present when "podcast" is in formats
    podcast_settings: Optional[dict] = None
    blog_settings: Optional[dict] = None
    social_posts_settings: Optional[dict] = None
    brand_profile: Optional[dict] = None
    include_brand_opening: bool = True
    include_brand_closing: bool = True
    defer_publishing: bool = False
