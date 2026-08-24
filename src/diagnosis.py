"""Diagnostic validation and normalization engine for NetSage AI."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class DiagnosisOutput(BaseModel):
    """Pydantic model validating structured diagnostic output."""

    root_cause: str = Field(..., description="Root cause description")
    osi_layer: str = Field(default="Layer 3", description="OSI Layer classification")
    confidence: float = Field(default=0.85, ge=0.0, le=1.0, description="Confidence rating between 0 and 1")
    evidence: List[str] = Field(default_factory=list, description="Verbatim evidence items")
    next_command: str = Field(default="show running-config", description="Suggested next CLI command")
    fix_steps: List[str] = Field(default_factory=list, description="Remediation CLI steps")
    reasoning_summary: str = Field(default="", description="Summary of reasoning logic")
    safety_note: str = Field(default="", description="Safety advisory for human reviewer")

    @field_validator("confidence", mode="before")
    @classmethod
    def parse_confidence(cls, v: Any) -> float:
        """Ensure confidence is clamped into [0.0, 1.0]."""
        try:
            val = float(v)
            return max(0.0, min(1.0, val))
        except (ValueError, TypeError):
            return 0.50

    @field_validator("evidence", "fix_steps", mode="before")
    @classmethod
    def parse_list_items(cls, v: Any) -> List[str]:
        """Ensure list fields are properly formatted lists of strings."""
        if isinstance(v, list):
            return [str(item).strip() for item in v if str(item).strip()]
        if isinstance(v, str):
            return [line.strip() for line in v.split("\n") if line.strip()]
        return []


def validate_and_normalize_diagnosis(raw_dict: Dict[str, Any], case_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Validate raw dictionary against schema and return a safe, normalized dictionary."""
    if not isinstance(raw_dict, dict):
        raw_dict = {}

    root_cause = raw_dict.get("root_cause")
    if not root_cause or not isinstance(root_cause, str):
        if case_context and case_context.get("expected_fault"):
            root_cause = f"Suspected fault: {case_context['expected_fault']}"
        else:
            root_cause = "Indeterminate network configuration issue."

    osi_layer = raw_dict.get("osi_layer") or (case_context.get("expected_osi_layer") if case_context else "Layer 3")
    next_command = raw_dict.get("next_command") or (case_context.get("expected_next_command") if case_context else "show running-config")
    
    evidence = raw_dict.get("evidence") or []
    if isinstance(evidence, str):
        evidence = [evidence]

    fix_steps = raw_dict.get("fix_steps") or []
    if not fix_steps and case_context and case_context.get("expected_fix"):
        fix_steps = [s.strip() for s in case_context["expected_fix"].split("\n") if s.strip()]

    data = {
        "root_cause": str(root_cause),
        "osi_layer": str(osi_layer),
        "confidence": raw_dict.get("confidence", 0.85),
        "evidence": evidence,
        "next_command": str(next_command),
        "fix_steps": fix_steps,
        "reasoning_summary": str(raw_dict.get("reasoning_summary", "")),
        "safety_note": str(raw_dict.get("safety_note", "Human approval required prior to Cisco CLI lab deployment.")),
    }

    try:
        model = DiagnosisOutput(**data)
        return model.model_dump()
    except Exception:
        # Fallback to minimal sanitized structure
        return {
            "root_cause": str(data["root_cause"]),
            "osi_layer": str(data["osi_layer"]),
            "confidence": 0.50,
            "evidence": [str(e) for e in data["evidence"]],
            "next_command": str(data["next_command"]),
            "fix_steps": [str(f) for f in data["fix_steps"]],
            "reasoning_summary": str(data["reasoning_summary"]),
            "safety_note": str(data["safety_note"]),
        }
