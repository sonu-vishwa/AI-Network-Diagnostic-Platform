"""Unit tests for audit logging and metrics in src/audit.py."""

import json
from pathlib import Path
import pytest
from src.audit import AuditLogger


def test_audit_record_and_metrics(tmp_path: Path):
    test_log = tmp_path / "test_audit.jsonl"
    logger = AuditLogger(log_path=test_log)

    # 1. Record Accepted
    logger.record_decision(
        case_id="NET-001",
        ai_diagnosis={"root_cause": "Fault 1", "confidence": 0.9},
        checker_findings={"status": "CLEAN"},
        human_decision="ACCEPTED",
        human_comment="Looks good",
    )

    # 2. Record Edited
    logger.record_decision(
        case_id="NET-002",
        ai_diagnosis={"root_cause": "Fault 2", "confidence": 0.8},
        checker_findings={"status": "CLEAN"},
        human_decision="EDITED",
        human_comment="Updated fix commands",
        edited_diagnosis={"fix_steps": ["step 1", "step 2"]},
    )

    # 3. Record Rejected
    logger.record_decision(
        case_id="NET-003",
        ai_diagnosis={"root_cause": "Fault 3", "confidence": 0.7},
        checker_findings={"status": "CLEAN"},
        human_decision="REJECTED",
        human_comment="Wrong diagnosis",
    )

    records = logger.load_all_records()
    assert len(records) == 3

    metrics = logger.calculate_metrics()
    assert metrics["total_reviewed"] == 3
    assert metrics["accepted_count"] == 1
    assert metrics["edited_count"] == 1
    assert metrics["rejected_count"] == 1
    assert metrics["agreement_rate"] == 33.33
    assert metrics["correction_rate"] == 66.67
