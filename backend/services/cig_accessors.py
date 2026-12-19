"""Small adapters that keep format prompts compatible with old project states."""


def key_point_text(point) -> str:
    if isinstance(point, dict):
        return str(point.get("text") or point.get("point") or "").strip()
    return str(point or "").strip()


def key_point_evidence_label(point) -> str:
    if not isinstance(point, dict):
        return ""
    refs = []
    for evidence in point.get("evidence", []) or []:
        if isinstance(evidence, dict) and evidence.get("source_id") and evidence.get("passage_id"):
            refs.append(f"{evidence['source_id']}/{evidence['passage_id']}")
    if refs:
        return "; evidence: " + ", ".join(refs)
    status = point.get("support_status")
    if status == "unsupported":
        return "; evidence warning: unsupported by retrieved passages"
    return ""


def narrative_sections(cig: dict) -> list[dict]:
    """Read the canonical narrative field, or adapt the legacy structure field."""
    if not isinstance(cig, dict):
        return []
    narrative = cig.get("narrative")
    if isinstance(narrative, list):
        return [
            {
                "title": item.get("title") or item.get("beat", ""),
                "intent": item.get("intent") or item.get("description", ""),
                "position": item.get("position", index),
            }
            for index, item in enumerate(narrative, start=1)
            if isinstance(item, dict)
        ]
    structure = cig.get("structure", cig.get("sections", []))
    if not isinstance(structure, list):
        return []
    return [
        {
            "title": item.get("beat", "") if isinstance(item, dict) else str(item),
            "intent": item.get("description", "") if isinstance(item, dict) else "",
            "position": index,
        }
        for index, item in enumerate(structure, start=1)
    ]
