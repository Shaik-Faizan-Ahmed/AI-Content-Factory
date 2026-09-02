from services.web_search_service import WebSearchService
from services.web_scraper_service import WebScraperService


# How many search results to retrieve
_SEARCH_RESULTS = 5

# How many of those results to actually scrape (scraping is slow — be selective)
_SCRAPE_LIMIT = 3

# Minimum words a line needs to be kept when stripping boilerplate — nav
# fragments, standalone numbers, and list bullets are usually 1-3 words.
_MIN_LINE_WORDS = 4


def _strip_boilerplate(text: str) -> str:
    kept = []
    for line in text.split("\n"):
        stripped = line.strip()
        if len(stripped.split()) >= _MIN_LINE_WORDS:
            kept.append(stripped)
    return "\n".join(kept)


class RAGService:
    """
    Retrieval-Augmented Generation orchestrator.

    Flow:
        1. Search Google for the topic → top N result URLs + snippets
        2. Scrape the top M URLs → extract clean text
        3. Build a grounded context string to inject into the research prompt
        4. Return both the context string and the source list (for citation tracking)

    If web search is unavailable (missing API keys) or all scrapes fail,
    returns empty context + empty sources so the pipeline still runs — just
    without RAG grounding, same behaviour as before Phase 3.
    """

    def __init__(self):
        self.searcher = WebSearchService()
        self.scraper  = WebScraperService()

    def retrieve(self, topic: str) -> tuple[str, list[dict]]:
        """
        Returns:
            context  — formatted string ready to inject into a prompt
            sources  — list of { title, url, snippet } for citation tracking
        """
        if not self.searcher.available:
            print("[RAGService] Web search unavailable — skipping retrieval.")
            return "", []

        results = self.searcher.search(topic, num=_SEARCH_RESULTS)
        if not results:
            print("[RAGService] No search results returned.")
            return "", []

        sources = results  # all results stored as citations

        # Scrape the top M for full-text grounding
        docs = []
        scraped = 0
        for result in results:
            if scraped >= _SCRAPE_LIMIT:
                break
            url  = result["url"]
            text = self.scraper.fetch(url)
            if text:
                cleaned = _strip_boilerplate(text)
                docs.append({
                    "title":     result["title"],
                    "url":       url,
                    "content":   cleaned,
                    "authority": result.get("authority", "LOW AUTHORITY"),
                })
                scraped += 1
                print(f"[RAGService] Scraped: {url} ({len(cleaned)} chars after boilerplate strip, was {len(text)})")
            else:
                print(f"[RAGService] Skipped (empty): {url}")

        if not docs:
            # Fall back to snippets only — still better than pure LLM memory
            print("[RAGService] No pages scraped — using snippets as fallback context.")
            snippet_blocks = []
            for r in results:
                if r["snippet"]:
                    snippet_blocks.append(
                        f"Source: {r['title']}\nURL: {r['url']}\n{r['snippet']}"
                    )
            context = "\n\n---\n\n".join(snippet_blocks)
            return context, sources

        # Build grounded context string, with an explicit authority label per
        # source so the LLM knows which documents to trust more.
        blocks = []
        for doc in docs:
            blocks.append(
                f"### {doc['title']} [{doc['authority']}]\nURL: {doc['url']}\n\n{doc['content']}"
            )

        context = (
            "The following documents were retrieved from the web, each labeled "
            "with a source authority level (HIGH AUTHORITY / MEDIUM AUTHORITY / "
            "LOW AUTHORITY). Prefer HIGH AUTHORITY sources when documents "
            "disagree. Use these documents as your primary source of truth. "
            "If a fact is not explicitly stated in the documents above, say you "
            "don't know rather than guessing or filling the gap from general "
            "knowledge.\n\n"
            + "\n\n---\n\n".join(blocks)
        )

        print(f"[RAGService] Context built: {len(context)} chars from {len(docs)} documents")
        return context, sources
