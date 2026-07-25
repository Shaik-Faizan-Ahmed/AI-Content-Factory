from pydantic import BaseModel
from typing import Optional


class CreateProjectRequest(BaseModel):

    topic: str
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
