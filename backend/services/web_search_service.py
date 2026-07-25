import os
import json
import urllib.request
import urllib.parse
import urllib.error

from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class WebSearchService:
    """
    Uses SerpAPI's Google web-search engine to retrieve real web results
    for a given query.

    Requires in .env:
        SERPAPI_RAG_KEY  — dedicated key for RAG text search (preferred)
        SERPAPI_KEY      — used as a fallback if SERPAPI_RAG_KEY is not set
                            (same account/quota as real image search)

    Falls back gracefully to an empty result list if no key is available
    or the request fails, so the pipeline still runs (just without RAG grounding).
    """

    BASE_URL = "https://serpapi.com/search.json"

    def __init__(self):
        self.api_key = os.getenv("SERPAPI_RAG_KEY", "").strip() or os.getenv("SERPAPI_KEY", "").strip()
        self.available = bool(self.api_key)

        if not self.available:
            print("[WebSearchService] SERPAPI_RAG_KEY / SERPAPI_KEY "
                  "not set — web search disabled, RAG will be skipped.")

    def search(self, query: str, num: int = 5) -> list[dict]:
        """
        Returns up to `num` results, each a dict:
            { "title": str, "url": str, "snippet": str }
        Returns [] on any failure.
        """
        if not self.available:
            return []

        params = urllib.parse.urlencode({
            "engine":  "google",
            "q":       query,
            "api_key": self.api_key,
            "num":     min(num, 10),
            "hl":      "en",
            "gl":      "us",
        })

        request = urllib.request.Request(
            f"{self.BASE_URL}?{params}",
            headers={"Accept": "application/json"},
        )

        try:
            with urllib.request.urlopen(request, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"[WebSearchService] Search failed for '{query}': {e}")
            return []

        if "error" in data:
            print(f"[WebSearchService] SerpAPI error for '{query}': {data['error']}")
            return []

        results = []
        for item in data.get("organic_results", []):
            results.append({
                "title":   item.get("title", ""),
                "url":     item.get("link", ""),
                "snippet": item.get("snippet", ""),
            })
            if len(results) >= num:
                break

        print(f"[WebSearchService] '{query}' → {len(results)} results")
        return results
