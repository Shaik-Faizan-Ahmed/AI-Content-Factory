import re


class BlogSEOService:
    """
    Derives SEO metadata for a blog post from the already-compiled
    blog_content (title, meta_description, tags). Deliberately does NOT
    call the AI again — everything it needs was already produced by
    BlogCompilerService, so this stage is deterministic and near-instant.
    """

    @staticmethod
    def _slugify(title: str) -> str:
        slug = title.lower().strip()
        slug = re.sub(r"[^a-z0-9\s-]", "", slug)
        slug = re.sub(r"[\s_]+", "-", slug)
        slug = re.sub(r"-+", "-", slug).strip("-")
        return slug[:80].rstrip("-")

    @staticmethod
    def generate(blog_content: dict, site_url: str = "") -> dict:
        title = blog_content.get("title", "").strip()
        meta_description = blog_content.get("meta_description", "").strip()
        tags = blog_content.get("tags", []) or []

        slug = BlogSEOService._slugify(title) if title else ""
        focus_keyword = tags[0] if tags else ""
        canonical_url = f"{site_url.rstrip('/')}/{slug}" if site_url and slug else ""

        schema_markup = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": title,
            "description": meta_description,
            "keywords": ", ".join(tags),
        }
        if canonical_url:
            schema_markup["url"] = canonical_url

        return {
            "slug": slug,
            "focus_keyword": focus_keyword,
            "og_title": title,
            "og_description": meta_description,
            "canonical_url": canonical_url,
            "schema_markup": schema_markup,
        }
