import re
from models.project_state import ProjectState
from services.ai_service import AIService
from services.json_service import JsonService
from services.scene_plan_validator import ScenePlanValidator
from services.project_state_service import ProjectStateService
from services.project_status_service import ProjectStatusService

# Average speaking speed: ~2.5 words per second
WORDS_PER_SECOND = 2.5
MIN_SCENE_DURATION = 3   # seconds — never shorter than this
MAX_SCENE_DURATION = 60  # seconds — sanity cap


def _calc_duration_from_narration(narration: str) -> int:
    words = len(narration.split())
    duration = int(words / WORDS_PER_SECOND)
    return max(MIN_SCENE_DURATION, min(duration, MAX_SCENE_DURATION))


def _fix_durations(scene_plan: list, total_duration: int) -> list:
    for scene in scene_plan:
        duration = scene.get("duration", 0)
        if not duration or not isinstance(duration, (int, float)) or duration == 0:
            scene["duration"] = _calc_duration_from_narration(scene.get("narration", ""))
        else:
            scene["duration"] = max(MIN_SCENE_DURATION, min(int(duration), MAX_SCENE_DURATION))
    return scene_plan


def _count_script_scenes(script: str) -> int:
    """Count how many [SCENE_X] markers exist in the script."""
    return len(re.findall(r'\[SCENE_\d+\]', script))


def _scenes_have_content(scene_plan) -> bool:
    """
    Reject a scene plan where the LLM returned the right *count* of scenes
    but left them empty (blank narration / visual_description). This is a
    common local-model failure mode that a pure count check misses.
    """
    if not scene_plan:
        return False
    for scene in scene_plan:
        if not isinstance(scene, dict):
            return False
        narration = (scene.get("narration") or "").strip()
        visual = (scene.get("visual_description") or "").strip()
        if len(narration) < 3 or len(visual) < 3:
            return False
    return True


def _build_scene_plan_from_script(script: str, target_duration: int) -> list:
    """
    Fallback: split the script on [SCENE_X] markers and build the plan
    directly without relying on the LLM's JSON output.
    """
    parts = re.split(r'\[SCENE_(\d+)\]', script)
    # parts = ['', '1', 'narration text', '2', 'narration text', ...]
    scenes = []
    i = 1
    while i < len(parts) - 1:
        scene_num_str = parts[i].strip()
        narration = parts[i + 1].strip()
        if narration:
            try:
                scene_num = int(scene_num_str)
            except ValueError:
                scene_num = len(scenes) + 1
            scenes.append({
                "scene_number": scene_num,
                "duration": _calc_duration_from_narration(narration),
                "narration": narration,
                "visual_description": f"Visual for scene {scene_num}: {narration[:80]}...",
            })
        i += 2
    if scenes:
        return scenes

    # Some script prompts return clean prose instead of explicit scene markers.
    # Keep that narration usable by splitting at paragraph/sentence boundaries.
    clean_script = re.sub(r"\[(?:HOOK|INTRO|OUTRO|CTA|SCENE[_ ]?\d+)[^\]]*\]", " ", script or "", flags=re.IGNORECASE)
    paragraphs = [re.sub(r"\s+", " ", part).strip() for part in re.split(r"\n\s*\n", clean_script) if part.strip()]
    if not paragraphs:
        paragraphs = [re.sub(r"\s+", " ", clean_script).strip()]
    paragraphs = [paragraph for paragraph in paragraphs if paragraph]
    if not paragraphs:
        return []

    # Keep scenes readable and avoid making one full narration-length image.
    chunks = []
    for paragraph in paragraphs:
        sentences = re.split(r"(?<=[.!?])\s+", paragraph)
        current = ""
        for sentence in sentences:
            if current and len((current + " " + sentence).split()) > 45:
                chunks.append(current)
                current = sentence
            else:
                current = f"{current} {sentence}".strip()
        if current:
            chunks.append(current)

    for scene_num, narration in enumerate(chunks, start=1):
        scenes.append({
            "scene_number": scene_num,
            "duration": _calc_duration_from_narration(narration),
            "narration": narration,
            "visual_description": f"Illustrative footage related to: {narration[:160]}",
        })
    return scenes


def _complete_scene_fields(scene_plan: list) -> list:
    """Repair optional/blank model visual descriptions without discarding narration."""
    completed = []
    for index, scene in enumerate(scene_plan, start=1):
        if not isinstance(scene, dict):
            continue
        narration = str(scene.get("narration") or scene.get("naration") or "").strip()
        if len(narration) < 3:
            continue
        visual = str(scene.get("visual_description") or "").strip()
        if len(visual) < 3:
            visual = f"Illustrative footage related to: {narration[:160]}"
        try:
            number = int(scene.get("scene_number") or index)
        except (TypeError, ValueError):
            number = index
        completed.append({
            **scene,
            "scene_number": number,
            "duration": scene.get("duration") or _calc_duration_from_narration(narration),
            "narration": narration,
            "visual_description": visual,
        })
    return completed


class ScenePlannerAgent:

    def run(self, state: ProjectState) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="planning_scenes",
            current_step="scene_planning",
            progress=30
        )

        expected_scenes = _count_script_scenes(state.script)
        print(f"[ScenePlannerAgent] Script has {expected_scenes} scene(s). Target duration: {state.duration}s")

        ai = AIService(state.ai_model)

        prompt = f"""Convert this video script into a JSON array of scenes.

Script:
{state.script}

Rules:
- One object per [SCENE_X] marker
- Fields: scene_number (int), duration (int seconds), narration (exact text), visual_description (string)
- Duration = word count divided by 2.5, minimum 3
- Return ONLY the JSON array, nothing else

Example output:
[{{"scene_number": 1, "duration": 10, "narration": "Text here", "visual_description": "What to show"}}]"""

        response = ai.generate(prompt)
        print(f"[ScenePlannerAgent] Raw LLM response (first 500 chars): {response[:500]}")

        parsed = None
        try:
            parsed = JsonService.parse_json(response)
            if isinstance(parsed, dict):
                for key in ("scenes", "scene_plan", "data"):
                    if key in parsed and isinstance(parsed[key], list):
                        parsed = parsed[key]
                        break
        except Exception as e:
            print(f"[ScenePlannerAgent] JSON parse failed: {e}")

        # ── VALIDATION: did we get all scenes, with real content? ──────────
        parsed = _complete_scene_fields(parsed) if isinstance(parsed, list) else parsed
        scene_count_ok = (
            parsed is not None
            and isinstance(parsed, list)
            and len(parsed) >= max(1, expected_scenes)
            and _scenes_have_content(parsed)
        )

        if not scene_count_ok:
            got = len(parsed) if parsed else 0
            reason = "empty/garbage content" if (parsed and isinstance(parsed, list) and len(parsed) >= max(1, expected_scenes)) else f"got {got}, expected {expected_scenes}"
            print(f"[ScenePlannerAgent] ⚠ Scene plan invalid ({reason}). Using script fallback.")
            parsed = _build_scene_plan_from_script(state.script, state.duration)
            print(f"[ScenePlannerAgent] Fallback produced {len(parsed)} scenes.")

        # Keep scene durations based on narration length. The selected duration
        # is a target, not a forced runtime; VoiceAgent later aligns this plan
        # to the actual synthesized narration duration.
        parsed = _fix_durations(parsed, state.duration)

        print(f"[ScenePlannerAgent] Final scene count: {len(parsed)}")
        print(f"[ScenePlannerAgent] Scene durations: {[s['duration'] for s in parsed]}")
        print(f"[ScenePlannerAgent] Total: {sum(s['duration'] for s in parsed)}s / target: {state.duration}s")

        state.scene_plan = parsed
        ScenePlanValidator.validate(state.scene_plan)
        ProjectStateService.save_scene_plan(state.project_id, state.scene_plan)
        return state
