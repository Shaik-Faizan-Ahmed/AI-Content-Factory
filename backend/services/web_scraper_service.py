import urllib.request
import urllib.error
from html.parser import HTMLParser


# Tags whose text content we completely discard
_SKIP_TAGS = {
    "script", "style", "noscript", "nav", "footer",
    "header", "aside", "form", "button", "svg", "img",
    "figure", "figcaption", "iframe", "meta", "link",
}

# Max characters we extract from any single page
_MAX_CHARS = 6000

# Minimum chars for a text chunk to be kept (filters out noise like ".", " |")
_MIN_CHUNK = 30


class _TextExtractor(HTMLParser):

    def __init__(self):
        super().__init__()
        self._depth  = 0          # nesting depth inside a skip tag
        self._chunks = []
        self._buf    = []

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP_TAGS:
            self._depth += 1

    def handle_endtag(self, tag):
        if tag in _SKIP_TAGS:
            self._depth = max(0, self._depth - 1)
        if tag in {"p", "h1", "h2", "h3", "h4", "li", "td", "div", "br"}:
            self._flush()

    def handle_data(self, data):
        if self._depth == 0:
            self._buf.append(data)

    def _flush(self):
        text = " ".join(self._buf).strip()
        self._buf = []
        if len(text) >= _MIN_CHUNK:
            self._chunks.append(text)

    def get_text(self) -> str:
        self._flush()
        return "\n".join(self._chunks)


class WebScraperService:
    """
    Fetches a URL and extracts clean readable text using stdlib only
    (urllib + html.parser — no BeautifulSoup, no requests).

    Returns a plain string truncated to _MAX_CHARS, or "" on any failure.
    """

    @staticmethod
    def fetch(url: str, timeout: int = 8) -> str:
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (compatible; AIContentFactory/1.0; "
                        "+https://github.com/your-org/ai-content-factory)"
                    ),
                    "Accept": "text/html,application/xhtml+xml",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                content_type = resp.headers.get("Content-Type", "")
                if "html" not in content_type.lower():
                    return ""
                raw_html = resp.read(500_000).decode("utf-8", errors="ignore")

        except Exception as e:
            print(f"[WebScraperService] Failed to fetch {url}: {e}")
            return ""

        parser = _TextExtractor()
        try:
            parser.feed(raw_html)
        except Exception:
            pass

        text = parser.get_text()
        if len(text) > _MAX_CHARS:
            text = text[:_MAX_CHARS] + "..."

        return text.strip()
