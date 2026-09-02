from models.project_state import ProjectState
from services.ai_service import AIService
from services.rag_service import RAGService
from services.project_status_service import ProjectStatusService


class ResearchAgent:

    def run(self, state: ProjectState) -> ProjectState:

        ProjectStatusService.update(
            project_id=state.project_id,
            status="researching",
            current_step="research",
            progress=10
        )

        # ── Step 1: Retrieve real web documents ───────────────────────────
        print(f"[ResearchAgent] Retrieving web documents for: {state.topic}")
        rag = RAGService()
        rag_context, sources = rag.retrieve(state.topic)

        state.sources = sources
        if sources:
            print(f"[ResearchAgent] {len(sources)} sources retrieved, "
                  f"RAG context: {len(rag_context)} chars")
        else:
            print("[ResearchAgent] No RAG context — falling back to LLM memory only.")

        # Let the frontend know we have sources and are now writing the report
        ProjectStatusService.update(
            project_id=state.project_id,
            status="researching",
            current_step="research",
            progress=12,
        )

        # ── Step 2: Build grounded research prompt ────────────────────────
        ai = AIService(state.ai_model)

        if rag_context:
            prompt = f"""You are a research analyst.

Your task is to research the following topic for a video script:

TOPIC: {state.topic}

You have been given real web documents retrieved specifically for this topic.
Base your research primarily on these documents. Do not fabricate facts.

RETRIEVED DOCUMENTS:
{rag_context}

Using the documents above, produce a structured research report with:

1. Key Concepts — core ideas the viewer needs to understand
2. Important Facts — specific, verifiable facts from the sources
3. Timeline — chronological context where relevant
4. Key People / Entities — who or what is most important to mention
5. Sources — list the URLs from the documents above

Be factual, concise, and focused on what would make an engaging and accurate video.
"""
        else:
            # Graceful degradation — no web docs, use LLM knowledge only
            prompt = f"""You are a research analyst.

Research the following topic for a video script:

TOPIC: {state.topic}

Return a structured report with:

1. Key Concepts
2. Important Facts
3. Timeline
4. Key People / Entities
5. Sources (if known)

Be factual and focused on what would make an engaging and accurate video.
"""

        # ── Step 3: Generate research ─────────────────────────────────────
        state.research = ai.generate(prompt)
        print(f"[ResearchAgent] Research complete: {len(state.research)} chars")

        return state
