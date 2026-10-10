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


def _convert_and_save(image_bytes: bytes, output_path: Path, target_width: int = TARGET_WIDTH, target_height: int = TARGET_HEIGHT):
    """Convert any image format to a properly sized, center-cropped PNG at the given dimensions."""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")

    # Reject tiny placeholder images
    if img.width < MIN_DIMENSION or img.height < MIN_DIMENSION:
        raise ValueError(
            f"Image too small ({img.width}x{img.height}) — likely a placeholder."
        )

    img_ratio    = img.width / img.height
    target_ratio = target_width / target_height

    if img_ratio > target_ratio:
        new_height = target_height
        new_width  = int(img.width * target_height / img.height)
    else:
        new_width  = target_width
        new_height = int(img.height * target_width / img.width)

    img = img.resize((new_width, new_height), Image.LANCZOS)

    left = (new_width  - target_width)  // 2
    top  = (new_height - target_height) // 2
    img  = img.crop((left, top, left + target_width, top + target_height))

    img.save(str(output_path), format="PNG")


class RealImageService:

    @staticmethod
    def search_images(query: str, limit: int = 8) -> list[dict]:
        """Return selectable, reuse-filtered image search results with attribution metadata."""
        if not SERPAPI_KEY:
            raise ValueError("SERPAPI_KEY not set in .env")
        params = {
            "engine": "google_images", "q": query, "api_key": SERPAPI_KEY,
            "num": limit, "safe": "active", "hl": "en", "tbs": "il:cl",
        }
        response = requests.get(SERPAPI_URL, params=params, timeout=20)
        response.raise_for_status()
        results = response.json().get("images_results", [])
        output = []
        for item in results[:limit]:
            image_url = item.get("original", "")
            if not image_url.startswith("https://"):
                continue
            source_url = item.get("link", "")
            license_details = item.get("license_details")
            if not isinstance(license_details, str) or not license_details.strip():
                license_details = "Reuse filter applied; verify the image license at its source."
            output.append({
                "image_url": image_url,
                "thumbnail_url": item.get("thumbnail", ""),
                "title": item.get("title", "Untitled image"),
                "source_name": item.get("source", "Unknown source"),
                "source_url": source_url if source_url.startswith("https://") else "",
                "license": license_details,
            })
        return output

    @staticmethod
    def fetch_selected(query: str, image_url: str, output_path: Path,
                       target_width: int = TARGET_WIDTH, target_height: int = TARGET_HEIGHT) -> str:
        """Only download a selected URL if it is in the reuse-filtered search results for this topic."""
        allowed = {item["image_url"] for item in RealImageService.search_images(query, limit=20)}
        if image_url not in allowed:
            raise ValueError("Selected image is no longer in the topic's reuse-filtered search results. Search again.")
        return RealImageService.download_image(image_url, output_path, target_width, target_height)

    @staticmethod
    def download_image(url: str, output_path: Path, target_width: int = TARGET_WIDTH, target_height: int = TARGET_HEIGHT) -> str:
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

        _convert_and_save(response.content, output_path, target_width, target_height)
        return str(output_path)

    @staticmethod
    def fetch(query: str, output_path: Path, target_width: int = TARGET_WIDTH, target_height: int = TARGET_HEIGHT) -> str:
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
                return RealImageService.download_image(url, output_path, target_width, target_height)
            except Exception as e:
                errors.append(f"{url} -> {e}")
                continue

        raise ValueError(
            f"All download attempts failed for query '{query}'.\n" +
            "\n".join(errors)
        )
