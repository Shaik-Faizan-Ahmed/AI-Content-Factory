"""Small, per-project hybrid retriever for the bounded web corpus.

It combines BM25 term matching with a locally executed SentenceTransformer.
No vector database or remote embedding API is used. If the local embedding
model cannot be loaded, BM25 remains available and the caller receives a
warning so the reduced retrieval mode is visible.
"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
import math
import os
import re
from typing import Any


_TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
_DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
_DEFAULT_REVISION = "c9745ed1d9f207416be6d2e6f8de32d1f16199bf"


def _tokens(text: str) -> list[str]:
    return [token.casefold() for token in _TOKEN_RE.findall(text or "")]


def _bm25_scores(query: str, documents: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    """Compute BM25 scores without requiring another runtime dependency."""
    tokenized = [_tokens(document) for document in documents]
    query_terms = _tokens(query)
    if not tokenized or not query_terms:
        return [0.0] * len(documents)

    doc_freq: Counter[str] = Counter()
    for tokens in tokenized:
        doc_freq.update(set(tokens))
    count = len(tokenized)
    average_length = sum(map(len, tokenized)) / max(count, 1)
    scores: list[float] = []

    for tokens in tokenized:
        frequencies = Counter(tokens)
        length = len(tokens)
        score = 0.0
        for term in query_terms:
            frequency = frequencies.get(term, 0)
            if not frequency:
                continue
            df = doc_freq[term]
            inverse_frequency = math.log(1.0 + (count - df + 0.5) / (df + 0.5))
            denominator = frequency + k1 * (1.0 - b + b * length / max(average_length, 1.0))
            score += inverse_frequency * frequency * (k1 + 1.0) / denominator
        scores.append(score)
    return scores


@lru_cache(maxsize=2)
def _load_embedding_model(model_name: str, revision: str):
    # Import lazily so the API and tasks that do not run research don't pay
    # the torch/SentenceTransformers import cost.
    from sentence_transformers import SentenceTransformer

    try:
        # Prefer the local Hugging Face cache. This avoids unnecessary network
        # checks on every Windows machine that already has the model.
        return SentenceTransformer(model_name, revision=revision, local_files_only=True)
    except Exception:
        if os.getenv("RAG_EMBEDDING_OFFLINE", "0").strip().lower() in {"1", "true", "yes"}:
            raise
        # First use can fetch the model; the caller records a warning and uses
        # BM25 if the download is unavailable.
        return SentenceTransformer(model_name, revision=revision)


class HybridRetriever:
    """Ranks a small set of source passages using BM25 + local embeddings."""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or os.getenv("RAG_EMBEDDING_MODEL", _DEFAULT_MODEL)
        self.model_revision = os.getenv("RAG_EMBEDDING_REVISION", _DEFAULT_REVISION)

    def rank(self, query: str, chunks: list[dict[str, Any]], top_k: int = 8) -> tuple[list[dict[str, Any]], list[str]]:
        if not chunks:
            return [], ["No source passages were available for retrieval."]

        documents = [str(chunk.get("text", "")) for chunk in chunks]
        lexical = _bm25_scores(query, documents)
        lexical_order = sorted(range(len(chunks)), key=lambda i: lexical[i], reverse=True)
        lexical_ranks = {index: rank + 1 for rank, index in enumerate(lexical_order)}

        semantic: list[float] | None = None
        warnings: list[str] = []
        try:
            model = _load_embedding_model(self.model_name, self.model_revision)
            vectors = model.encode(
                [query, *documents],
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
            semantic = [float(vectors[0] @ vector) for vector in vectors[1:]]
        except Exception as exc:
            warnings.append(
                f"Local semantic retrieval was unavailable ({type(exc).__name__}); results use BM25 keyword matching only."
            )

        semantic_ranks: dict[int, int] = {}
        if semantic is not None:
            semantic_order = sorted(range(len(chunks)), key=lambda i: semantic[i], reverse=True)
            semantic_ranks = {index: rank + 1 for rank, index in enumerate(semantic_order)}

        # Reciprocal-rank fusion avoids mixing incomparable BM25 and cosine
        # score scales. Authority is a small tie-breaker, never a substitute
        # for passage relevance.
        fusion_constant = 60
        ranked: list[dict[str, Any]] = []
        for index, chunk in enumerate(chunks):
            score = 1.0 / (fusion_constant + lexical_ranks[index])
            if index in semantic_ranks:
                score += 1.0 / (fusion_constant + semantic_ranks[index])
            ranked_chunk = dict(chunk)
            ranked_chunk.update({
                "bm25_score": round(lexical[index], 6),
                "semantic_score": round(semantic[index], 6) if semantic is not None else None,
                "retrieval_score": round(score, 8),
            })
            ranked.append(ranked_chunk)

        ranked.sort(key=lambda item: (item["retrieval_score"], item.get("authority_score", 0)), reverse=True)
        selected = ranked[:max(1, top_k)]
        for position, item in enumerate(selected, start=1):
            item["retrieval_rank"] = position
        return selected, warnings
