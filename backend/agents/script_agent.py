import json
from models.project_state import ProjectState
from services.ai_service import AIService
from services.project_status_service import ProjectStatusService
from services.brand_profile_service import BrandProfileService
from services.cig_accessors import key_point_evidence_label, key_point_text, narrative_sections
from services.script_cleaner import ScriptCleaner


class ScriptAgent:

    def run(self, state: ProjectState) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="writing_script",
            current_step="script",
            progress=20,
        )

        if state.custom_script and state.custom_script.strip():
            state.script = state.custom_script.strip()
            return state

        ai = AIService(state.ai_model)

        scene_counts = {30: 3, 60: 5, 90: 7, 180: 10, 300: 15, 600: 20}

        style_rules = {
            "educational":  "Educational tone, like a teacher.\nStructure: Hook -> Explain the concept clearly -> Simple examples -> Summary.\nUse simple, clear language.",
            "documentary":  "Documentary narrative style, like a Netflix documentary.\nStructure: Cinematic hook -> Narrative journey -> Key facts -> Powerful ending.\nProfessional, dramatic, cinematic tone.",
            "storytelling": "Storytelling style, like a story narrator.\nStructure: Introduce a character or scenario -> Present a problem -> Take the viewer on a journey -> Resolve it.\nEmotional, engaging, curious tone.",
            "news":         "News & commentary style, like a news anchor.\nStructure: Headline -> Key facts -> Analysis -> Conclusion.\nProfessional, journalistic tone.",
            "product_ad":   "Product advertisement style.\nStructure: Problem -> Solution -> Benefits -> Call to action.\nPersuasive, high energy tone. End with a strong call to action.",
            "podcast":      "Podcast host style.\nStructure: Introduce the topic -> Discuss it naturally -> Share an opinion -> Give a takeaway.\nConversational, relaxed tone.",
            "motivational": "Motivational speaker style.\nStructure: Pain -> Challenge -> Mindset shift -> Motivation.\nPowerful, inspirational, emotionally charged tone.",
            "listicle":     "Listicle style, like a Top 10 YouTube channel.\nStructure: Quick intro -> Point 1 -> Point 2 -> Point 3 -> Conclusion.\nFast, organized, easy to follow tone.",
            "comparison":   "Comparison style, like a product reviewer.\nStructure: Introduction -> Feature comparison -> Pros -> Cons -> Verdict.\nObjective, analytical, balanced tone.",
            "brainrot":     "GenZ brainrot style. Maximum chaos, maximum internet brain-rot energy.\nUse viral GenZ slang: skibidi, gyat, rizz, sigma, fanum tax, no cap, bussin, mewing, NPC behavior, Ohio, sigma grindset.\nShort, punchy, chaotic sentences. Still accurately explain the real topic underneath all the slang.",
        }

        target_words = round(state.duration * 2.5)
        scene_count = scene_counts.get(state.duration, max(3, round(state.duration / 12)))
        duration_instruction = (
            f"Approximate spoken runtime target: {state.duration} seconds "
            f"(about {target_words} words at a typical narration pace). Treat this as a target, NOT a hard word or time limit. "
            "Aim to stay reasonably close (roughly within 25% when natural), but keep complete, natural narration rather than "
            "padding or cutting it to hit an exact duration. For a 30-second target, a complete script around 23–40 seconds "
            "is acceptable. Required enabled brand opening/closing lines may extend the runtime; never omit them just to "
            "meet the target. "
            f"Organize the script into {scene_count} scenes, with no per-scene word cap."
        )
        style_instruction    = style_rules.get(state.video_type.lower(), style_rules["educational"])

        cig = getattr(state, "content_intent_graph", {})

        if cig and cig.get("key_points"):
            key_points_text = "\n".join([
                f"- {key_point_text(kp)} [importance: {kp.get('importance', 'medium')}]"
                f"{key_point_evidence_label(kp)}"
                for kp in cig.get("key_points", [])
            ])
            structure_text = "\n".join([
                f"{beat.get('position', i+1)}. {beat.get('title', '')}: {beat.get('intent', '')}"
                for i, beat in enumerate(narrative_sections(cig))
            ])
            content_context = f"""CONTENT INTENT GRAPH (structured content intelligence — use this as your primary source):

Topic: {cig.get('topic', state.topic)}
Summary: {cig.get('summary', '')}
Hook: {cig.get('hook', '')}
Audience: {cig.get('audience', '')}
Tone: {cig.get('tone', state.video_type)}

Key Points (ONLY use facts from this list — do not fabricate):
{key_points_text}

Narrative Structure to Follow:
{structure_text}

Raw Research (additional context):
{state.research[:1000] if state.research else 'None'}

Grounding status: {cig.get('grounding_status', 'legacy/unknown')}
Grounding warnings: {"; ".join(cig.get('grounding_warnings', [])) or 'None'}"""
        else:
            content_context = f"""Research (use this as your factual source of truth):
{state.research}"""

        fmt = "social" if hasattr(state, "parent_project_id") else "video"
        brand_instructions = BrandProfileService.prompt_context(
            getattr(state, "brand_profile", {}), fmt,
            include_opening=getattr(state, "include_brand_opening", True),
            include_closing=getattr(state, "include_brand_closing", True),
        )
        format_brand_rules = (
            "Enabled video opening and closing directions are required script content, even when they are not facts about the topic. Preserve their brand identity or key idea while bridging naturally to/from the topic. Place the opening in the first spoken line and the closing in the final spoken line."
            if fmt == "video"
            else "Follow applicable social brand hook, ending, signature phrase, and visual-style guidance without inventing factual claims."
        )

        prompt = f"""You are a professional script writer.

Language: {state.language}
Video Type: {state.video_type}

Requirements:
{style_instruction}

{duration_instruction}

{content_context}

{brand_instructions}

IMPORTANT:
- Return ONLY the script in the requested [SCENE_X] format. Do not add an introduction to your answer such as "Here is the script", "This is a 30-second video", or any other production note.
- Every spoken word must be natural narration addressed to the audience. Never speak instructions, labels, duration targets, format names, or explanations of what you are generating.
- Do NOT describe visuals, camera shots, or music.
- Do NOT write NARRATOR or character names.
        - For factual claims about the topic, use only facts present in the Key Points above. Do not fabricate.
        - {format_brand_rules}

Format:

[SCENE_1]
Narration text here.

[SCENE_2]
Narration text here.

Continue until all scenes are completed.
"""

        state.script = ScriptCleaner.remove_generation_preamble(ai.generate(prompt))

        return state
