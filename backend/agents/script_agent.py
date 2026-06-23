from models.project_state import (
    ProjectState
)

from services.gemini_service import (
    GeminiService
)

from services.project_status_service import (
    ProjectStatusService
)


class ScriptAgent:

    def __init__(self):

        self.gemini = (
            GeminiService()
        )

    def run(
        self,
        state: ProjectState
    ) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="writing_script",
            current_step="script",
            progress=20
        )

        if state.custom_script and state.custom_script.strip():
            state.script = state.custom_script.strip()
            return state

        duration_rules = {

            30: (
                "Maximum 80 words.\n"
                "Exactly 3 scenes."
            ),

            60: (
                "Maximum 150 words.\n"
                "Exactly 5 scenes."
            ),

            90: (
                "Maximum 220 words.\n"
                "Exactly 7 scenes."
            ),

            180: (
                "Maximum 450 words.\n"
                "Exactly 10 scenes."
            ),

            300: (
                "Maximum 700 words.\n"
                "Exactly 15 scenes."
            ),

            600: (
                "Maximum 1400 words.\n"
                "Exactly 20 scenes."
            )
        }

        style_rules = {

            "educational":
            """
Educational tone, like a teacher.

Structure: Hook -> Explain the concept clearly -> Simple examples -> Summary.

Use simple, clear language.

Focus on teaching, not entertaining.
""",

            "documentary":
            """
Documentary narrative style, like a Netflix documentary.

Structure: Cinematic hook -> Narrative journey -> Key facts -> Powerful ending.

Professional, dramatic, cinematic tone.

Fact driven storytelling.
""",

            "storytelling":
            """
Storytelling style, like a story narrator.

Structure: Introduce a character or scenario -> Present a problem -> Take the viewer on a journey -> Resolve it.

Emotional, engaging, curious tone.
""",

            "news":
            """
News & commentary style, like a news anchor.

Structure: Headline -> Key facts -> Analysis -> Conclusion.

Professional, journalistic, current-events tone.
""",

            "product_ad":
            """
Product advertisement style, like a marketing expert.

Structure: Problem -> Solution -> Benefits -> Call to action.

Persuasive, high energy, marketing tone.

End with a strong call to action.
""",

            "podcast":
            """
Podcast host style.

Structure: Introduce the topic -> Discuss it naturally -> Share an opinion -> Give a takeaway.

Conversational, relaxed, natural speaking tone, like talking to a friend.
""",

            "motivational":
            """
Motivational speaker style.

Structure: Pain -> Challenge -> Mindset shift -> Motivation.

Powerful, inspirational, emotionally charged tone.

Push the viewer toward action.
""",

            "listicle":
            """
Listicle style, like a Top 10 YouTube channel.

Structure: Quick intro -> Point 1 -> Point 2 -> Point 3 (continue as needed) -> Conclusion.

Fast, organized, easy to follow tone.

Number each point clearly inside the narration (e.g. "Number one...").
""",

            "comparison":
            """
Comparison style, like a product reviewer.

Structure: Introduction -> Feature comparison -> Pros -> Cons -> Verdict.

Objective, analytical, balanced tone.
""",

            "brainrot":
            """
GenZ brainrot style. Maximum chaos, maximum internet brain-rot energy.

Structure: Unhinged hook -> rapid-fire chaotic explanation of the topic -> random meme tangents -> abrupt absurd conclusion.

Use viral GenZ slang naturally and frequently: skibidi, gyat, rizz, sigma, fanum tax, no cap, bussin, mewing, NPC behavior, Ohio, sigma grindset, sussy, brain rot, edge, "and that's on", "it's giving", "literally shaking".

Short, punchy, chaotic sentences. Ironic, exaggerated, meme-driven hype.

IMPORTANT: still actually explain the real topic accurately underneath all the slang. The brain rot is the delivery style, not a replacement for the real information.

Do not repeat the same slang word over and over, mix it up naturally.
"""
        }

        duration_instruction = (
            duration_rules.get(
                state.duration,
                duration_rules[60]
            )
        )

        if state.scene_count and state.scene_count > 0:
            lines = duration_instruction.split("\n")
            lines = [l for l in lines if "scenes" not in l.lower()]
            lines.append(f"Exactly {state.scene_count} scenes.")
            duration_instruction = "\n".join(lines)

        style_instruction = (
            style_rules.get(
                state.video_type.lower(),
                style_rules["educational"]
            )
        )

        prompt = f"""
You are a professional script writer.

Language:
{state.language}

Video Type:
{state.video_type}

Requirements:

{style_instruction}

{duration_instruction}

IMPORTANT:

Return ONLY narration.

Do NOT describe visuals.

Do NOT describe camera shots.

Do NOT describe music.

Do NOT write NARRATOR.

Format:

[SCENE_1]
Narration

[SCENE_2]
Narration

Continue until all scenes are completed.

Research:

{state.research}
"""

        state.script = (
            self.gemini.generate(
                prompt
            )
        )

        return state
