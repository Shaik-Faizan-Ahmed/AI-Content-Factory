import os
import json
import urllib.request
import urllib.parse
import urllib.error

from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

_TRUSTED_DOMAINS = {
    "wikipedia.org":  10,
    "britannica.com": 9,
    "reuters.com":    8,
    "apnews.com":     8,
    "bbc.com":        8,
    "bbc.co.uk":      8,
    "theguardian.com":7,
    "nytimes.com":    7,
    "npr.org":        7,
    "nature.com":     9,
    "sciencedirect.com": 8,
    "pubmed.ncbi.nlm.nih.gov": 9,
    "gov":            8,
    "edu":            8,
}

_PENALISED_KEYWORDS = [
    "fan", "unofficial", "satire", "parody", "commentary",
    "forum", "reddit", "quora", "answers", "wiki.fandom",
    "buzzfeed", "listverse",
]


def _score_url(url: str, title: str) -> int:
    url_lower   = url.lower()
    title_lower = title.lower()

    for kw in _PENALISED_KEYWORDS:
        if kw in url_lower or kw in title_lower:
            return -1

    for domain, score in _TRUSTED_DOMAINS.items():
        if domain in url_lower:
            return score

    if ".gov" in url_lower:
        return 8
    if ".edu" in url_lower:
        return 7
    if ".org" in url_lower:
        return 5

    return 3


def _authority_label(score: int) -> str:
    if score >= 8:
        return "HIGH AUTHORITY"
    if score >= 5:
        return "MEDIUM AUTHORITY"
    if score >= 0:
        return "LOW AUTHORITY"
    return "PENALISED"


class WebSearchService:

    BASE_URL = "https://serpapi.com/search.json"

    def __init__(self):
        self.api_key  = os.getenv("SERPAPI_RAG_KEY", "").strip() or os.getenv("SERPAPI_KEY", "").strip()
        self.available = bool(self.api_key)

        if not self.available:
            print("[WebSearchService] SERPAPI_RAG_KEY / SERPAPI_KEY not set — web search disabled.")

    def search(self, query: str, num: int = 5) -> list[dict]:
        if not self.available:
            return []

        params = urllib.parse.urlencode({
            "engine":  "google",
            "q":       query,
            "api_key": self.api_key,
            "num":     min(num + 3, 10),
            "hl":      "en",
            "gl":      "us",
        })

        req = urllib.request.Request(
            f"{self.BASE_URL}?{params}",
            headers={"Accept": "application/json"},
        )

        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"[WebSearchService] Search failed for '{query}': {e}")
            return []

        if "error" in data:
            print(f"[WebSearchService] SerpAPI error: {data['error']}")
            return []

        raw = []
        for position, item in enumerate(data.get("organic_results", []), start=1):
            url   = item.get("link", "")
            title = item.get("title", "")
            score = _score_url(url, title)
            host = urllib.parse.urlsplit(url).hostname or ""
            raw.append({
                "title":     title,
                "url":       url,
                "snippet":   item.get("snippet", ""),
                "score":     score,
                "authority_score": max(0, score),
                "authority": _authority_label(max(0, score)),
                "domain":    host.lower().removeprefix("www."),
                "search_rank": position,
                "penalised_source": score < 0,
            })

        # Keep the search engine's relevance order. Domain reputation and
        # keyword penalties remain metadata for downstream ranking rather
        # than hard filters that can discard a relevant result.
        raw.sort(key=lambda r: (r["search_rank"], r["penalised_source"], -r["authority_score"]))
        results = raw[:num]

        print(f"[WebSearchService] '{query}' → {len(results)} results (search relevance retained; authority recorded)")
        for r in results:
            flag = " [review source quality]" if r["penalised_source"] else ""
            print(f"  [{r['authority']}] {r['url']}{flag}")

        return results
