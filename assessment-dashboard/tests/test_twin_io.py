import json
from pathlib import Path

import pytest

from framework import case_to_assessment, evaluate, load_data
from twin_io import (
    TwinFileError,
    assessment_to_json,
    json_schema,
    parse_twin_file,
    results_to_json,
    template_json,
)

DATA = load_data()
ROOT = Path(__file__).resolve().parents[1]


def summary(result):
    return (
        result["maturity"],
        tuple(t["status"] for t in result["tiers"]),
        tuple(g["score"] for g in result["trust"]),
    )


@pytest.mark.parametrize("case", DATA["cases"], ids=lambda c: c["name"][:3])
def test_round_trip_keeps_evaluation(case):
    a = case_to_assessment(case)
    a2, _ = parse_twin_file(assessment_to_json(a, DATA), DATA)
    assert a2.evidence == a.evidence
    assert summary(evaluate(a2, DATA)) == summary(evaluate(a, DATA))


def test_template_loads_as_empty_assessment():
    a, warnings = parse_twin_file(template_json(DATA).encode(), DATA)
    assert a.name == "My healthcare digital twin"
    assert a.evidence == {}
    assert any("No evidence" in w for w in warnings)


@pytest.mark.parametrize("path", sorted((ROOT / "examples").glob("*.json")), ids=lambda p: p.name)
def test_example_files_load(path):
    a, _ = parse_twin_file(path.read_bytes(), DATA)
    assert a.name


def test_labels_and_aliases_accepted():
    raw = json.dumps({
        "twin": {"name": "x", "level": "system"},
        "connection": {"direction": "Both directions", "automation": "automatic",
                       "frequency": "real-time", "entity_source": "Simulated"},
        "evidence": {"1A": "Reported by developers", "V1": "verified", "E2": True},
    })
    a, _ = parse_twin_file(raw, DATA)
    assert (a.level, a.direction, a.automation, a.frequency, a.entity_source) == (
        "System", "both", "auto", "Near real time", "sim")
    assert a.evidence == {"1a": "reported", "V1": "verified", "E2": "reported"}
    assert evaluate(a, DATA)["maturity"] == "Digital twin (simulated entity)"


def test_list_of_checks_and_flat_file():
    a, _ = parse_twin_file(json.dumps({"name": "flat", "direction": "in", "evidence": ["1a", "1b"]}), DATA)
    assert a.name == "flat" and a.direction == "in"
    assert a.evidence == {"1a": "reported", "1b": "reported"}


def test_framework_case_format_accepted():
    a, warnings = parse_twin_file(json.dumps(DATA["cases"][0]), DATA)
    assert a.name == DATA["cases"][0]["name"]
    assert any("case entry" in w for w in warnings)


def test_unknown_ids_are_warned_not_fatal():
    a, warnings = parse_twin_file(json.dumps({"twin": {"name": "x"}, "evidence": {"9z": "reported", "1a": "reported"}}), DATA)
    assert a.evidence == {"1a": "reported"}
    assert any("9z" in w for w in warnings)


@pytest.mark.parametrize("raw, fragment", [
    ("not json", "Not valid JSON"),
    ("[1, 2]", "Top level"),
    ('{"twin": {}}', "twin.name is required"),
    ('{"twin": {"name": "x", "level": "Organ"}}', "twin.level"),
    ('{"twin": {"name": "x"}, "connection": {"direction": "sideways"}}', "connection.direction"),
    ('{"twin": {"name": "x"}, "connection": {"standards": "yes"}}', "connection.standards"),
    ('{"twin": {"name": "x"}, "evidence": {"1a": "maybe"}}', "evidence.1a"),
])
def test_invalid_files_raise_clear_errors(raw, fragment):
    with pytest.raises(TwinFileError) as exc:
        parse_twin_file(raw.encode(), DATA)
    assert any(fragment in e for e in exc.value.errors)


def test_all_errors_reported_together():
    raw = '{"twin": {"level": "Organ"}, "connection": {"direction": "sideways"}}'
    with pytest.raises(TwinFileError) as exc:
        parse_twin_file(raw, DATA)
    assert len(exc.value.errors) == 3


def test_oversized_file_rejected():
    with pytest.raises(TwinFileError):
        parse_twin_file(b" " * 1_000_001, DATA)


def test_results_json_contains_evaluation():
    a = case_to_assessment(DATA["cases"][0])
    out = json.loads(results_to_json(evaluate(a, DATA), a, DATA))
    assert set(out["evaluation"]["tiers"]) == {"T1", "T2", "T3", "T4", "T5"}
    assert out["evaluation"]["trust"]["V"]["total"] == 4


def test_schema_file_is_current():
    on_disk = json.loads((ROOT / "schema" / "dt-assessment-1.0.schema.json").read_text())
    assert on_disk == json_schema(DATA)
