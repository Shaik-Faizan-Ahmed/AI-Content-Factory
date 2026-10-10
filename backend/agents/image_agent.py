import time
from pathlib import Path

from models.project_state import ProjectState
from services.storage_service import StorageService
from services.project_status_service import ProjectStatusService
from services.image_service import ImageService
from services.real_image_service import RealImageService, _clean_query
from services.project_full_state_service import ProjectFullStateService
from services.ai_service import AIService
from services.aspect_ratio_service import AspectRatioService
from services.brand_profile_service import BrandProfileService


STYLE_PROMPTS = {
    "documentary":        "Documentary photography. National Geographic style. Professional photography. Real world imagery.",
    "realistic":          "Ultra realistic. Photorealistic. Natural lighting. Real world details.",
    "anime":              "Anime art style. Japanese animation. Vibrant colors. Detailed characters.",
    "pixar":              "Pixar style. 3D animated movie. Family friendly. Expressive characters.",
    "motion_graphics":    "Modern motion graphics. Infographic style. Clean design. Professional presentation visuals.",
    "ai_generated":       "Creative AI artwork. Futuristic. Highly detailed. Modern generative art.",
    "product_commercial": "Luxury product advertisement. Studio lighting. Commercial photography. Premium branding visuals.",
    "cinematic":          "Hollywood cinematic frame. Movie scene. Dramatic lighting. High production quality.",
}


def _build_search_query(topic: str, visual_description: str, ai: AIService) -> str:
    """Ask the AI to convert a cinematic visual description into a short Google search query."""
    prompt = (
        f"Convert this visual description into a short 3 to 5 word Google image search query.\n"
        f"The query must be specific and searchable.\n"
        f"Topic of the video: {topic}\n"
        f"Visual description: {visual_description}\n"
        f"Return ONLY the search query. No explanation. No punctuation at the end."
    )
    try:
        raw   = ai.generate(prompt)
        query = _clean_query(raw)
        if not query or len(query.split()) > 10:
            return topic
        print(f"[ImageAgent] Search query: {query}")
        return query
    except Exception as e:
        print(f"[ImageAgent] Query reformatter failed: {e} — using topic as fallback.")
        return topic


class ImageAgent:

    def run(self, state: ProjectState) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="generating_images",
            current_step="image_generation",
            progress=50
        )

        use_real     = getattr(state, "image_source", "ai") == "real"
        ai_model     = getattr(state, "ai_model", "cloud_ai")
        style_prompt = STYLE_PROMPTS.get(state.style.lower(), STYLE_PROMPTS["documentary"])
        brand_format = "social" if hasattr(state, "parent_project_id") else "video"
        brand_common = BrandProfileService.section(getattr(state, "brand_profile", {}), "common")
        brand_specific = BrandProfileService.section(getattr(state, "brand_profile", {}), brand_format)
        brand_visuals = "\n".join(filter(None, [
            f"Brand visual direction: {brand_specific.get('visual_style') or brand_common.get('visual_style') or ''}",
            f"Brand color palette: {brand_specific.get('brand_colors') or brand_common.get('brand_colors') or ''}",
            f"Recurring visual motifs: {brand_specific.get('visual_motifs') or ''}",
        ]))
        images_dir   = StorageService.get_images_path(state.project_id)
        image_paths  = []

        # Generate/crop source images at the project's actual aspect ratio so
        # VideoAgent's later resize is a same-ratio scale, not a stretch that
        # distorts everything for non-16:9 projects (9:16, 1:1, 4:5).
        target_w, target_h = AspectRatioService.dimensions(getattr(state, "aspect_ratio", "16:9"))

        ai = AIService(ai_model) if use_real else None

        for scene in state.scene_plan:
            scene_number       = scene["scene_number"]
            visual_description = scene["visual_description"]
            image_path         = images_dir / f"scene_{scene_number}.png"

            print(f"[ImageAgent] Scene {scene_number} | source={'real' if use_real else 'ai'}")

            success = False

            if use_real:
                try:
                    query = _build_search_query(state.topic, visual_description, ai)
                    RealImageService.fetch(query=query, output_path=image_path, target_width=target_w, target_height=target_h)
                    print(f"[ImageAgent] Real image saved: {image_path}")
                    success = True
                except Exception as e:
                    print(f"[ImageAgent] Real image failed for scene {scene_number}: {e} — falling back to AI.")

            if not success:
                try:
                    prompt = f"{style_prompt}\n{brand_visuals}\n\nScene: {visual_description}\n\n4k. Professional quality. No text. No watermark."
                    ImageService.generate_image(prompt=prompt, output_path=image_path, width=target_w, height=target_h)
                    print(f"[ImageAgent] AI image saved: {image_path}")
                    success = True
                except Exception as e:
                    print(f"[ImageAgent] AI image also failed for scene {scene_number}: {e}")

            if success:
                image_paths.append({
                    "scene_number": scene_number,
                    "image_path":   str(image_path),
                })
                state.image_paths = list(image_paths)
                ProjectFullStateService.save(state)

            if not use_real:
                time.sleep(15)

        state.image_paths = image_paths
        return state
