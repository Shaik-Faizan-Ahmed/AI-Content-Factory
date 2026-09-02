ALLOWED_TONES = {
    "educational", "documentary", "storytelling", "news",
    "motivational", "conversational", "persuasive",
}


class CIGValidator:
    """
    Field-level validation/repair for the Content Intent Graph.

    ContentIntentGraphService already coerces top-level types (key_points /
    structure / keywords default to [] if missing or wrong type), but never
    checks what's *inside* those lists. If the LLM returns e.g. a list of
    plain strings instead of {point, source_url, importance} dicts, every
    downstream .get() call in ScriptAgent / BlogCompilerService would raise
    AttributeError deep into a pipeline run, with no indication the root
    cause was a malformed CIG.

    This repairs what it safely can (drops malformed items, fills sane
    defaults) and only raises when repair leaves the CIG unusable — no
    key points AND no structure beats means there's nothing left to ground
    either format's generation in.
    """

    @staticmethod
    def validate_and_repair(cig: dict) -> dict:
        if not isinstance(cig, dict):
            raise ValueError(f"CIG is not a dict: {type(cig)}")

        cig["key_points"] = CIGValidator._clean_key_points(cig.get("key_points", []))
        cig["structure"]  = CIGValidator._clean_structure(cig.get("structure", []))
        cig["keywords"]   = CIGValidator._clean_string_list(cig.get("keywords", []))

        if cig.get("tone") not in ALLOWED_TONES:
            print(f"[CIGValidator] Unrecognised tone '{cig.get('tone')}' — defaulting to 'educational'.")
            cig["tone"] = "educational"

        for field in ("topic", "summary", "hook", "audience"):
            if not isinstance(cig.get(field), str):
                cig[field] = "" if cig.get(field) is None else str(cig[field])

        if not cig["key_points"] and not cig["structure"]:
            raise ValueError(
                "CIG has no usable key_points or structure after validation — "
                "nothing left to ground script/blog generation in."
            )

        return cig

    @staticmethod
    def _clean_key_points(raw: list) -> list:
        if not isinstance(raw, list):
            return []
        cleaned = []
        for i, kp in enumerate(raw):
            if isinstance(kp, str):
                # LLM occasionally returns a flat list of strings instead of
                # {point, source_url, importance} objects — recoverable.
                kp = {"point": kp, "source_url": None, "importance": "medium"}
            if not isinstance(kp, dict) or not str(kp.get("point", "")).strip():
                print(f"[CIGValidator] Dropping malformed key_point at index {i}: {kp!r}")
                continue
            importance = kp.get("importance")
            if importance not in ("high", "medium", "low"):
                importance = "medium"
            cleaned.append({
                "point":       str(kp["point"]).strip(),
                "source_url":  kp.get("source_url") if isinstance(kp.get("source_url"), str) else None,
                "importance":  importance,
            })
        return cleaned

    @staticmethod
    def _clean_structure(raw: list) -> list:
        if not isinstance(raw, list):
            return []
        cleaned = []
        for i, beat in enumerate(raw):
            if isinstance(beat, str):
                beat = {"beat": beat, "description": ""}
            if not isinstance(beat, dict) or not str(beat.get("beat", "")).strip():
                print(f"[CIGValidator] Dropping malformed structure beat at index {i}: {beat!r}")
                continue
            cleaned.append({
                "beat":        str(beat["beat"]).strip(),
                "description": str(beat.get("description", "")).strip(),
            })
        return cleaned

    @staticmethod
    def _clean_string_list(raw: list) -> list:
        if not isinstance(raw, list):
            return []
        return [str(item).strip() for item in raw if isinstance(item, (str, int, float)) and str(item).strip()]
