from dataclasses import dataclass, field
from typing import Optional


# Valid conversation styles — affects script prompt tone and turn length
CONVERSATION_STYLES = ("casual", "interview", "storytelling", "debate")

# Valid voices reused from video
VALID_VOICES = ("narrator", "male", "female", "corporate", "energetic", "funny")


@dataclass
class PodcastTrackState:
    """
    State for the Podcast format track.

    Host model:
    - num_hosts:   1 (solo), 2 (duo), or 3 (panel)
    - host_voices: list of voice names, one per host (len == num_hosts)
      e.g. ["narrator", "energetic"] for a 2-host podcast
      e.g. ["narrator"] for solo

    Script is a list of dialogue turns:
    [{"host": 1, "line": "..."}, {"host": 2, "line": "..."}, ...]
    host value is 1-indexed int matching position in host_voices.

    Audio pipeline:
    - audio_segments: per-turn WAV paths, synthesised with the host's voice
    - audio_wav_path: stitched final WAV (raw asset)
    - audio_path:     converted MP3 (primary deliverable)
    """

    project_id:   str = ""
    topic:        str = ""
    language:     str = "english"
    mode:         str = "review"
    user_id:      str = ""
    ai_model:     str = "cloud_ai"
    research:     str = ""
    sources:      list = field(default_factory=list)
    content_intent_graph: dict = field(default_factory=dict)

    # ── Podcast-specific settings (from /generate/podcast) ───────────────
    duration:             int  = 300          # target episode length in seconds
    num_hosts:            int  = 2            # 1 = solo, 2 = duo, 3 = panel
    host_voices:          list = field(default_factory=lambda: ["narrator", "energetic"])
    conversation_style:   str  = "casual"     # casual | interview | storytelling | debate
    custom_script:        Optional[str] = None
    brand_profile:        dict = field(default_factory=dict)
    include_brand_opening: bool = True
    include_brand_closing: bool = True

    status:       str = "queued"
    current_step: str = "queued"
    progress:     int = 0

    # Script: list of {"host": int, "line": str}
    script: list = field(default_factory=list)

    # Per-turn WAV segment paths (temporary)
    audio_segments: list = field(default_factory=list)

    # Final output paths
    audio_wav_path: str = ""   # raw WAV kept as asset
    audio_path:     str = ""   # MP3 — primary deliverable
    mp3_path:       str = ""   # re-exported episode.mp3 (PodcastExportAgent)

    # ── Fields required by the reused Video agents (ThumbnailAgent/SEOAgent) ──
    # ThumbnailService reads state.image_source and writes state.thumbnail_paths;
    # SEOService reads state.video_type and writes state.seo_data. They must be
    # real dataclass fields so they survive asdict() and PodcastFullStateService.
    video_type:      str  = "podcast"
    image_source:    str  = "ai"
    thumbnail_paths: list = field(default_factory=list)
    seo_data:        dict = field(default_factory=dict)

    # Episode metadata (generated from CIG)
    episode_title:       str = ""
    episode_description: str = ""
    episode_number:      int = 0

    publish_data: dict = field(default_factory=dict)
    last_error:   Optional[dict] = None
