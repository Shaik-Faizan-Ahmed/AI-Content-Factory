from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PodcastTrackState:
    """
    State for the Podcast format track -- a two-host, audio-only dialogue
    episode. Reuses PodcastScriptAgent, PodcastVoiceAgent, PodcastExportAgent
    and PodcastPublishAgent (all dedicated, podcast-only agents) plus the
    generic ThumbnailAgent (cover art) and SEOAgent unmodified -- those two
    stages have no podcast-specific logic worth a dedicated agent for.

    Unlike SocialTrackState, project_id here is the REAL project id
    directly, not a namespaced fake id -- every dedicated podcast agent
    (PodcastScriptAgent, PodcastVoiceAgent, PodcastPublishAgent) and
    StorageService.get_podcast_path() already key off it directly, so a
    namespace split would break their FormatTrackService lookups rather
    than protect anything.
    """

    project_id: str = ""
    topic: str = ""
    video_type: str = "podcast"
    duration: int = 300
    language: str = "english"
    mode: str = "review"
    user_id: str = ""
    ai_model: str = "cloud_ai"
    image_source: str = "ai"
    host_a_voice: str = "narrator"
    host_b_voice: str = "male"
    status: str = "queued"
    current_step: str = "queued"
    progress: int = 0
    research: str = ""
    sources: list = field(default_factory=list)
    content_intent_graph: dict = field(default_factory=dict)
    script: list = field(default_factory=list)
    episode_title: str = ""
    episode_description: str = ""
    audio_segments: list = field(default_factory=list)
    audio_wav_path: str = ""
    audio_path: str = ""
    mp3_path: str = ""
    thumbnail_paths: list = field(default_factory=list)
    seo_data: dict = field(default_factory=dict)
    publish_data: dict = field(default_factory=dict)
    last_error: Optional[dict] = None
