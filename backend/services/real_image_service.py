import os
import requests
from pathlib import Path
from dotenv import load_dotenv
from PIL import Image
import io

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SERPAPI_KEY = os.getenv("SERPAPI_KEY")
SERPAPI_URL = "https://serpapi.com/search.json"

TARGET_WIDTH  = 1920
TARGET_HEIGHT = 1080
MIN_DIMENSION = 200  # reject images smaller than this in either dimension


def _clean_query(raw: str) -> str:
    """Strip junk prefixes Ollama tends to add."""
    # Take only the last non-empty line
    lines = [l.strip() for l in raw.strip().splitlines() if l.strip()]
    text = lines[-1] if lines else raw.strip()
    # Strip anything before a colon — e.g. "Search query: Mahesh Babu" -> "Mahesh Babu"
    if ":" in text:
        text = text.split(":", 1)[1].strip()
    # Strip surrounding quotes
    text = text.strip('"').strip("'")
    return text


def _convert_and_save(image_bytes: bytes, output_path: Path):
    """Convert any image format to a properly sized 1920x1080 PNG."""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")

    # Reject tiny placeholder images
    if img.width < MIN_DIMENSION or img.height < MIN_DIMENSION:
        raise ValueError(
            f"Image too small ({img.width}x{img.height}) — likely a placeholder."
        )

    img_ratio    = img.width / img.height
    target_ratio = TARGET_WIDTH / TARGET_HEIGHT

    if img_ratio > target_ratio:
        new_height = TARGET_HEIGHT
        new_width  = int(img.width * TARGET_HEIGHT / img.height)
    else:
        new_width  = TARGET_WIDTH
        new_height = int(img.height * TARGET_WIDTH / img.width)

    img = img.resize((new_width, new_height), Image.LANCZOS)

    left = (new_width  - TARGET_WIDTH)  // 2
    top  = (new_height - TARGET_HEIGHT) // 2
    img  = img.crop((left, top, left + TARGET_WIDTH, top + TARGET_HEIGHT))

    img.save(str(output_path), format="PNG")


class RealImageService:

    @staticmethod
    def download_image(url: str, output_path: Path) -> str:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }

        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        if "image" not in content_type:
            raise ValueError(f"URL did not return an image (got {content_type}): {url}")

        _convert_and_save(response.content, output_path)
        return str(output_path)

    @staticmethod
    def fetch(query: str, output_path: Path) -> str:
        """Search Google Images via SerpApi, download and normalise the first usable result."""

        if not SERPAPI_KEY:
            raise ValueError("SERPAPI_KEY not set in .env")

        params = {
            "engine":  "google_images",
            "q":       query,
            "api_key": SERPAPI_KEY,
            "num":     10,
            "safe":    "off",
            "hl":      "en",
            "gl":      "us",
        }

        response = requests.get(SERPAPI_URL, params=params, timeout=20)
        response.raise_for_status()
        data = response.json()

        results = data.get("images_results", [])
        if not results:
            raise ValueError(f"No image results for query: {query}")

        errors = []
        for item in results[:5]:
            url = item.get("original", "")
            if not url or not url.startswith("http"):
                continue
            try:
                return RealImageService.download_image(url, output_path)
            except Exception as e:
                errors.append(f"{url} -> {e}")
                continue

        raise ValueError(
            f"All download attempts failed for query '{query}'.\n" +
            "\n".join(errors)
        )
