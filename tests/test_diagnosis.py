"""Unit tests for schema validation and diagnosis normalization in src/diagnosis.py."""

import pytest
from src.diagnosis import DiagnosisOutput, validate_and_normalize_diagnosis


def test_valid_diagnosis_output():
    valid_data = {
        "root_cause": "Sub-interface shutdown.",
        "osi_layer": "Layer 3",
        "confidence": 0.95,
        "evidence": ["GigabitEthernet0/0.30 is down"],
        "next_command": "show ip interface brief",
        "fix_steps": ["configure terminal", "interface Gi0/0.30", "no shutdown"],
        "reasoning_summary": "Sub-interface requires administrative activation.",
        "safety_note": "Ensure physical interface is also up.",
    }
    validated = validate_and_normalize_diagnosis(valid_data)
    assert validated["root_cause"] == "Sub-interface shutdown."
    assert validated["confidence"] == 0.95
    assert len(validated["fix_steps"]) == 3


def test_confidence_clamping():
    data_high = {
        "root_cause": "Test fault",
        "confidence": 1.5,
    }
    val_high = validate_and_normalize_diagnosis(data_high)
    assert val_high["confidence"] == 1.0

    data_low = {
        "root_cause": "Test fault",
        "confidence": -0.5,
    }
    val_low = validate_and_normalize_diagnosis(data_low)
    assert val_low["confidence"] == 0.0


def test_empty_or_malformed_fallback():
    empty_dict = {}
    fallback = validate_and_normalize_diagnosis(empty_dict, case_context={"expected_fault": "Test expected"})
    assert "Test expected" in fallback["root_cause"]
    assert fallback["confidence"] >= 0.0


def test_invalid_json_string_parsing():
    from src.utils import safe_json_loads
    raw_bad = "```json\n{ invalid_json: true, \n```"
    result = safe_json_loads(raw_bad, default={"error": "failed"})
    assert result == {"error": "failed"}

    raw_good = "```json\n{\"root_cause\": \"Test fault\", \"confidence\": 0.9}\n```"
    parsed = safe_json_loads(raw_good)
    assert parsed.get("root_cause") == "Test fault"

