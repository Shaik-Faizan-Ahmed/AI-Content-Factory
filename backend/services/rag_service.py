from services.web_search_service import WebSearchService
from services.web_scraper_service import WebScraperService


# How many search results to retrieve
_SEARCH_RESULTS = 5

# How many of those results to actually scrape (scraping is slow — be selective)
_SCRAPE_LIMIT = 3

# Max chars per scraped document included in the context
_DOC_MAX_CHARS = 2000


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
                docs.append({
                    "title":   result["title"],
                    "url":     url,
                    "content": text[:_DOC_MAX_CHARS],
                })
                scraped += 1
                print(f"[RAGService] Scraped: {url} ({len(text)} chars)")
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

        # Build grounded context string
        blocks = []
        for doc in docs:
            blocks.append(
                f"### {doc['title']}\nURL: {doc['url']}\n\n{doc['content']}"
            )

        context = (
            "The following documents were retrieved from the web. "
            "Use them as your primary source of truth. "
            "Do not fabricate facts not present in these documents.\n\n"
            + "\n\n---\n\n".join(blocks)
        )

        print(f"[RAGService] Context built: {len(context)} chars from {len(docs)} documents")
        return context, sources
