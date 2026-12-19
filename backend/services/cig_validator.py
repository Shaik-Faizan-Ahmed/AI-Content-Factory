from __future__ import annotations

import re
from collections.abc import Iterable

from models.content_intent_graph import (
    ContentIntentGraph,
    ContentIntentGraphDraft,
)


def _normalize_quote(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip().casefold()


class CIGValidator:
    """Validate model structure and attach traceable, mechanically checked evidence."""

    @staticmethod
    def validate_and_build(
        raw: dict,
        sources: list[dict],
        evidence_chunks: list[dict],
        retrieval_warnings: Iterable[str] = (),
    ) -> dict:
        # Pydantic is the strict contract. Structural failures are raised to
        # the caller, which gets one corrective model attempt.
        draft = ContentIntentGraphDraft.model_validate(raw)
        warnings = list(dict.fromkeys(str(item) for item in retrieval_warnings if item))

        source_by_id = {
            str(source.get("id")): source
            for source in sources
            if isinstance(source, dict) and source.get("id")
        }
        chunk_by_id = {
            str(chunk.get("id")): chunk
            for chunk in evidence_chunks
            if isinstance(chunk, dict) and chunk.get("id")
        }

        checked_points: list[dict] = []
        claim_count = 0
        evidence_linked_count = 0

        for point in draft.key_points:
            point_data = point.model_dump()
            requested_source_ids = set(point_data["source_ids"])
            valid_source_ids: set[str] = set()
            valid_evidence: list[dict] = []
            quote_found = False

            for evidence in point_data["evidence"]:
                source_id = evidence["source_id"]
                passage_id = evidence["passage_id"]
                source = source_by_id.get(source_id)
                chunk = chunk_by_id.get(passage_id)
                if source is None or chunk is None or str(chunk.get("source_id")) != source_id:
                    warnings.append(f"A key point references unavailable evidence ({passage_id}).")
                    continue

                valid_source_ids.add(source_id)
                exact_quote_present = _normalize_quote(evidence["quote"]) in _normalize_quote(str(chunk.get("text", "")))
                evidence_record = {
                    **evidence,
                    "quote_present": exact_quote_present,
                }
                valid_evidence.append(evidence_record)
                quote_found = quote_found or exact_quote_present
                if not exact_quote_present:
                    warnings.append(f"A key point's quoted support was not found in passage {passage_id}.")

            unknown_ids = requested_source_ids.difference(source_by_id)
            if unknown_ids:
                warnings.append("A key point references a source ID that was not retrieved.")
            valid_source_ids.update(requested_source_ids.intersection(source_by_id))

            # A model-provided "interpretation" label is descriptive only; it
            # must not exempt a declarative key point from evidence checks.
            # Interpretive framing belongs in the narrative plan. Key points
            # are claims that downstream formats may repeat as facts.
            claim_count += 1
            if quote_found:
                support_status = "quote_present_unverified"
                evidence_linked_count += 1
            else:
                support_status = "unsupported"
                warnings.append("A key point has no matching source quotation; it is retained with an evidence warning.")

            point_data["source_ids"] = sorted(valid_source_ids)
            point_data["evidence"] = valid_evidence
            point_data["support_status"] = support_status
            checked_points.append(point_data)

        if not evidence_chunks:
            warnings.append("No retrieved passages are available. Generated factual content may rely on model knowledge.")
        elif any(chunk.get("evidence_level") == "snippet" for chunk in evidence_chunks):
            warnings.append("Some evidence comes from search snippets rather than scraped page text.")

        if claim_count:
            warnings.append(
                "Quoted text is checked for presence in the passage; this check does not prove that the passage entails the key point."
            )
        if evidence_chunks:
            warnings.append(
                "Evidence links are traceable, but automated semantic support checking for claims, summaries, and hooks is not enabled. Review factual wording before publication."
            )

        if not claim_count or evidence_linked_count == 0:
            grounding_status = "unavailable" if not evidence_chunks else "limited"
        elif evidence_linked_count < claim_count or any(
            chunk.get("evidence_level") == "snippet" for chunk in evidence_chunks
        ):
            grounding_status = "limited"
        else:
            grounding_status = "evidence_linked"

        canonical = ContentIntentGraph(
            schema_version="1.0",
            topic=draft.topic,
            summary=draft.summary,
            audience=draft.audience,
            tone=draft.tone,
            hook=draft.hook,
            keywords=draft.keywords,
            narrative=[item.model_dump() for item in draft.narrative],
            key_points=checked_points,
            sources=sources,
            evidence_chunks=evidence_chunks,
            grounding_status=grounding_status,
            grounding_warnings=list(dict.fromkeys(warnings)),
        )
        return canonical.model_dump()
