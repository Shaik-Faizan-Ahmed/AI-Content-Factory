import json
from models.project_state import ProjectState
from services.ai_service import AIService
from services.project_status_service import ProjectStatusService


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

        duration_rules = {
            30:  "STRICT LIMIT: Maximum 70 words total across ALL scenes.\nExactly 3 scenes. Each scene max 25 words.",
            60:  "STRICT LIMIT: Maximum 140 words total across ALL scenes.\nExactly 5 scenes. Each scene max 30 words.",
            90:  "STRICT LIMIT: Maximum 210 words total across ALL scenes.\nExactly 7 scenes. Each scene max 32 words.",
            180: "STRICT LIMIT: Maximum 420 words total across ALL scenes.\nExactly 10 scenes. Each scene max 45 words.",
            300: "STRICT LIMIT: Maximum 680 words total across ALL scenes.\nExactly 15 scenes. Each scene max 50 words.",
            600: "STRICT LIMIT: Maximum 1350 words total across ALL scenes.\nExactly 20 scenes. Each scene max 70 words.",
        }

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

        duration_instruction = duration_rules.get(state.duration, duration_rules[60])
        style_instruction    = style_rules.get(state.video_type.lower(), style_rules["educational"])

        cig = getattr(state, "content_intent_graph", {})

        if cig and cig.get("key_points"):
            key_points_text = "\n".join([
                f"- {kp.get('point', '')} [importance: {kp.get('importance', 'medium')}]"
                for kp in cig.get("key_points", [])
            ])
            structure_text = "\n".join([
                f"{i+1}. {beat.get('beat', '')}: {beat.get('description', '')}"
                for i, beat in enumerate(cig.get("structure", []))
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
{state.research[:1000] if state.research else 'None'}"""
        else:
            content_context = f"""Research (use this as your factual source of truth):
{state.research}"""

        prompt = f"""You are a professional script writer.

Language: {state.language}
Video Type: {state.video_type}

Requirements:
{style_instruction}

{duration_instruction}

{content_context}

IMPORTANT:
- Return ONLY narration text.
- Do NOT describe visuals, camera shots, or music.
- Do NOT write NARRATOR or character names.
- Only include facts present in the Key Points above. Do not fabricate.

Format:

[SCENE_1]
Narration text here.

[SCENE_2]
Narration text here.

Continue until all scenes are completed.
"""

        state.script = ai.generate(prompt)

        word_limits = {30: 70, 60: 140, 90: 210, 180: 420, 300: 680, 600: 1350}
        limit = word_limits.get(state.duration, 140)
        words = state.script.split()
        if len(words) > limit:
            print(f"[ScriptAgent] Script too long ({len(words)} words), trimming to {limit}.")
            state.script = " ".join(words[:limit])

        return state
