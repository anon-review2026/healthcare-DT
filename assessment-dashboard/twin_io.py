"""Import and export of digital twin assessments as JSON.

A twin description file has three parts:

    {
      "schema": "dt-assessment",
      "schema_version": "1.0",
      "twin":       { name, physical_entity, virtual_entity, twin_data, services, level },
      "connection": { direction, automation, frequency, entity_source, standards },
      "evidence":   { "<check id>": "none" | "reported" | "verified", ... }
    }

Only "twin.name" is required. Missing fields fall back to the dashboard
defaults, and checks that are not listed count as "none". Keys that start
with "_" (for example "_reference" in the template) are ignored on import.

Enum fields accept either the internal value or the label shown in the
dashboard, case-insensitively (e.g. "both" or "Both directions").
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from framework import (
    AUTO_OPTIONS,
    DIR_OPTIONS,
    EVIDENCE_NONE,
    EVIDENCE_REPORTED,
    EVIDENCE_VERIFIED,
    FREQ_OPTIONS,
    LEVEL_OPTIONS,
    SRC_OPTIONS,
    Assessment,
    case_to_assessment,
)

SCHEMA_NAME = "dt-assessment"
SCHEMA_VERSION = "1.0"
MAX_FILE_BYTES = 1_000_000
MAX_TEXT_CHARS = 2_000

TWIN_FIELDS = ["name", "physical_entity", "virtual_entity", "twin_data", "services"]


class TwinFileError(ValueError):
    """Raised when an uploaded file cannot be turned into an assessment."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def all_check_ids(data: dict[str, Any]) -> list[str]:
    ids = [c[0] for t in data["tiers"] for c in t["checks"]]
    ids += [c[0] for g in data["trust"] for c in g["checks"]]
    return ids


def check_catalogue(data: dict[str, Any]) -> dict[str, str]:
    """Check id -> readable label, used as a reference block in the template."""
    out: dict[str, str] = {}
    for t in data["tiers"]:
        for c in t["checks"]:
            core = " (core)" if c[2] else ""
            out[c[0]] = f"{t['id']} {t['name']}: {c[1]}{core}"
    for g in data["trust"]:
        for c in g["checks"]:
            out[c[0]] = f"{g['name']}: {c[1]}"
    return out


def _choice(value: Any, options: dict[str, str] | list[str], field: str,
            errors: list[str], aliases: dict[str, str] | None = None) -> str | None:
    """Match value against option keys or labels, case-insensitively."""
    if value is None:
        return None
    if not isinstance(value, str):
        errors.append(f"{field}: expected text, got {type(value).__name__}")
        return None
    v = value.strip().lower()
    lookup: dict[str, str] = {}
    if isinstance(options, dict):
        for k, label in options.items():
            lookup[k.lower()] = k
            lookup[label.lower()] = k
    else:
        for k in options:
            lookup[k.lower()] = k
    for alias, k in (aliases or {}).items():
        lookup[alias] = k
    if v in lookup:
        return lookup[v]
    allowed = list(options.keys()) if isinstance(options, dict) else list(options)
    errors.append(f"{field}: '{value}' is not one of {allowed}")
    return None


def _text(value: Any, field: str, errors: list[str]) -> str | None:
    if value is None:
        return None
    if not isinstance(value, (str, int, float)):
        errors.append(f"{field}: expected text, got {type(value).__name__}")
        return None
    s = str(value).strip()
    if len(s) > MAX_TEXT_CHARS:
        errors.append(f"{field}: longer than {MAX_TEXT_CHARS} characters")
        return None
    return s


def _evidence_value(value: Any) -> str | None:
    if value is True:
        return EVIDENCE_REPORTED
    if value in (False, None):
        return EVIDENCE_NONE
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("none", "not met", "no", "", "-", "—"):
            return EVIDENCE_NONE
        if v in ("reported", "reported by developers", "yes", "met"):
            return EVIDENCE_REPORTED
        if v in ("verified", "independently verified"):
            return EVIDENCE_VERIFIED
    return None


# ---------------------------------------------------------------------------
# import
# ---------------------------------------------------------------------------

def parse_twin_file(raw: bytes | str, data: dict[str, Any]) -> tuple[Assessment, list[str]]:
    """Parse uploaded bytes into an Assessment.

    Returns (assessment, warnings). Raises TwinFileError with all problems
    found if the file cannot be used.
    """
    if isinstance(raw, bytes):
        if len(raw) > MAX_FILE_BYTES:
            raise TwinFileError([f"File is larger than {MAX_FILE_BYTES // 1000} kB"])
        try:
            raw = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise TwinFileError(["File is not UTF-8 text"]) from None
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise TwinFileError([f"Not valid JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}"]) from None
    return assessment_from_dict(obj, data)


def assessment_from_dict(obj: Any, data: dict[str, Any]) -> tuple[Assessment, list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(obj, dict):
        raise TwinFileError(["Top level must be a JSON object { ... }"])

    # Accept the dashboard's own case format (framework_data.json entries).
    if "pe" in obj or "dir" in obj:
        if "name" not in obj:
            raise TwinFileError(["twin.name is required"])
        warnings.append("Read as a framework_data.json case entry")
        return _finish(case_to_assessment(obj), data, errors, warnings)

    schema = obj.get("schema")
    if schema not in (None, SCHEMA_NAME):
        warnings.append(f"Unexpected schema '{schema}'; reading anyway")
    version = obj.get("schema_version")
    if version not in (None, SCHEMA_VERSION):
        warnings.append(f"Schema version {version} differs from {SCHEMA_VERSION}; reading anyway")

    # Sections, with a flat-file fallback (fields at top level).
    twin = obj.get("twin", obj)
    conn = obj.get("connection", obj)
    if not isinstance(twin, dict):
        errors.append("twin: expected an object")
        twin = {}
    if not isinstance(conn, dict):
        errors.append("connection: expected an object")
        conn = {}

    texts = {f: _text(twin.get(f), f"twin.{f}", errors) for f in TWIN_FIELDS}
    if not texts["name"]:
        errors.append("twin.name is required")

    level = _choice(twin.get("level"), LEVEL_OPTIONS, "twin.level", errors,
                    aliases={"patient-level": "Patient", "system-level": "System",
                             "coupled patient-hospital": "Coupled"})
    direction = _choice(conn.get("direction"), DIR_OPTIONS, "connection.direction", errors,
                        aliases={"in": "in", "one-way": "in", "bidirectional": "both", "two-way": "both"})
    automation = _choice(conn.get("automation"), AUTO_OPTIONS, "connection.automation", errors,
                         aliases={"automatic": "auto", "automated": "auto", "manually": "manual"})
    frequency = _choice(conn.get("frequency"), FREQ_OPTIONS, "connection.frequency", errors,
                        aliases={"real time": "Near real time", "real-time": "Near real time",
                                 "event": "Per event"})
    source = _choice(conn.get("entity_source"), SRC_OPTIONS, "connection.entity_source", errors,
                     aliases={"simulated": "sim", "synthetic": "sim"})
    standards = conn.get("standards", False)
    if not isinstance(standards, bool):
        errors.append("connection.standards: expected true or false")
        standards = False

    # Evidence: object {id: value}, or a plain list of satisfied ids.
    known = set(all_check_ids(data))
    lookup = {k.lower(): k for k in known}
    evidence: dict[str, str] = {}
    raw_ev = obj.get("evidence", {})
    if isinstance(raw_ev, dict):
        raw_ev = dict(raw_ev)
    if isinstance(raw_ev, list):
        raw_ev = {cid: EVIDENCE_REPORTED for cid in raw_ev}
    if isinstance(raw_ev, dict) and isinstance(obj.get("checks"), list):  # back-compat with to_dict()
        for cid in obj["checks"]:
            raw_ev.setdefault(cid, EVIDENCE_REPORTED)
    if not isinstance(raw_ev, dict):
        errors.append("evidence: expected an object like {\"1a\": \"reported\"}")
        raw_ev = {}
    unknown = []
    for cid, val in raw_ev.items():
        if not isinstance(cid, str) or cid.startswith("_"):
            continue
        key = lookup.get(cid.strip().lower())
        if key is None:
            unknown.append(cid)
            continue
        ev = _evidence_value(val)
        if ev is None:
            errors.append(f"evidence.{cid}: '{val}' must be none, reported or verified")
            continue
        if ev != EVIDENCE_NONE:
            evidence[key] = ev
    if unknown:
        warnings.append("Ignored unknown check ids: " + ", ".join(sorted(map(str, unknown))))

    if errors:
        raise TwinFileError(errors)

    a = Assessment(
        name=texts["name"] or "",
        physical_entity=texts["physical_entity"] or "",
        virtual_entity=texts["virtual_entity"] or "",
        twin_data=texts["twin_data"] or "",
        services=texts["services"] or "",
        level=level or "Patient",
        direction=direction or "none",
        automation=automation or "manual",
        frequency=frequency or "Offline",
        entity_source=source or "real",
        standards=standards,
        evidence=evidence,
    )
    for f, default in [("level", level), ("direction", direction), ("automation", automation),
                       ("frequency", frequency), ("entity_source", source)]:
        if default is None:
            warnings.append(f"{f} not given; using the dashboard default")
    return _finish(a, data, errors, warnings)


def _finish(a: Assessment, data, errors, warnings):
    if not a.evidence:
        warnings.append("No evidence checks were marked as reported or verified")
    return a, warnings


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------

def assessment_to_dict(a: Assessment, data: dict[str, Any], include_all_checks: bool = True) -> dict[str, Any]:
    ids = all_check_ids(data)
    if include_all_checks:
        evidence = {cid: a.evidence.get(cid, EVIDENCE_NONE) for cid in ids}
    else:
        evidence = {cid: a.evidence[cid] for cid in ids if cid in a.evidence}
    return {
        "schema": SCHEMA_NAME,
        "schema_version": SCHEMA_VERSION,
        "exported": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "twin": {
            "name": a.name,
            "physical_entity": a.physical_entity,
            "virtual_entity": a.virtual_entity,
            "twin_data": a.twin_data,
            "services": a.services,
            "level": a.level,
        },
        "connection": {
            "direction": a.direction,
            "automation": a.automation,
            "frequency": a.frequency,
            "entity_source": a.entity_source,
            "standards": a.standards,
        },
        "evidence": evidence,
    }


def assessment_to_json(a: Assessment, data: dict[str, Any]) -> str:
    return json.dumps(assessment_to_dict(a, data), indent=2, ensure_ascii=False)


def template_dict(data: dict[str, Any]) -> dict[str, Any]:
    d = assessment_to_dict(Assessment(name="My healthcare digital twin"), data)
    d.pop("exported", None)
    d["_instructions"] = (
        "Fill in the twin and connection sections, then set each evidence check to "
        "'none', 'reported' (reported by the developers) or 'verified' (independently verified). "
        "Upload the file in the dashboard sidebar. Keys starting with '_' are ignored."
    )
    d["_allowed_values"] = {
        "twin.level": LEVEL_OPTIONS,
        "connection.direction": list(DIR_OPTIONS.keys()),
        "connection.automation": list(AUTO_OPTIONS.keys()),
        "connection.frequency": FREQ_OPTIONS,
        "connection.entity_source": list(SRC_OPTIONS.keys()),
        "connection.standards": [True, False],
        "evidence.<id>": [EVIDENCE_NONE, EVIDENCE_REPORTED, EVIDENCE_VERIFIED],
    }
    d["_reference"] = check_catalogue(data)
    return d


def template_json(data: dict[str, Any]) -> str:
    return json.dumps(template_dict(data), indent=2, ensure_ascii=False)


def results_to_json(result: dict[str, Any], a: Assessment, data: dict[str, Any],
                    guidance: dict[str, Any] | None = None) -> str:
    """Assessment plus its evaluation (and LLM guidance if generated)."""
    out = assessment_to_dict(a, data)
    out["evaluation"] = {
        "integration_maturity": result["maturity"],
        "tiers": {t["id"]: {"name": t["name"], "status": t["status_label"],
                            "satisfied": t["satisfied"], "core_missing": t["core_missing"]}
                  for t in result["tiers"]},
        "trust": {g["id"]: {"name": g["name"], "score": g["score"], "total": g["total"],
                            "satisfied": g["satisfied"]}
                  for g in result["trust"]},
        "evidence_checks_satisfied": f"{result['evidence_done']}/{result['evidence_total']}",
        "reported": result.get("n_reported", 0),
        "verified": result.get("n_verified", 0),
    }
    if guidance:
        out["guidance"] = guidance
    return json.dumps(out, indent=2, ensure_ascii=False, default=str)


def json_schema(data: dict[str, Any]) -> dict[str, Any]:
    """JSON Schema (draft 2020-12) describing the twin description file."""
    ev_enum = {"type": "string", "enum": [EVIDENCE_NONE, EVIDENCE_REPORTED, EVIDENCE_VERIFIED]}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "dt-assessment-1.0.schema.json",
        "title": "Healthcare digital twin assessment",
        "type": "object",
        "required": ["twin"],
        "properties": {
            "schema": {"const": SCHEMA_NAME},
            "schema_version": {"type": "string"},
            "twin": {
                "type": "object",
                "required": ["name"],
                "properties": {
                    "name": {"type": "string", "minLength": 1, "maxLength": MAX_TEXT_CHARS},
                    "physical_entity": {"type": "string", "maxLength": MAX_TEXT_CHARS},
                    "virtual_entity": {"type": "string", "maxLength": MAX_TEXT_CHARS},
                    "twin_data": {"type": "string", "maxLength": MAX_TEXT_CHARS},
                    "services": {"type": "string", "maxLength": MAX_TEXT_CHARS},
                    "level": {"enum": LEVEL_OPTIONS},
                },
            },
            "connection": {
                "type": "object",
                "properties": {
                    "direction": {"enum": list(DIR_OPTIONS.keys())},
                    "automation": {"enum": list(AUTO_OPTIONS.keys())},
                    "frequency": {"enum": FREQ_OPTIONS},
                    "entity_source": {"enum": list(SRC_OPTIONS.keys())},
                    "standards": {"type": "boolean"},
                },
            },
            "evidence": {
                "type": "object",
                "properties": {cid: ev_enum for cid in all_check_ids(data)},
                "additionalProperties": False,
            },
        },
    }
