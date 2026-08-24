"""Audit Logging and Agreement Metrics Engine for NetSage AI.

Maintains an immutable JSONL audit trail of all AI diagnoses and human review actions
(Accept, Edit, Reject), enforcing responsible AI governance.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from src.utils import LOGS_DIR

AUDIT_LOG_PATH = LOGS_DIR / "audit_log.jsonl"


class AuditLogger:
    """Audit logger managing records in logs/audit_log.jsonl."""

    def __init__(self, log_path: Optional[Path] = None):
        self.log_path = log_path or AUDIT_LOG_PATH
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.log_path.exists():
            self.log_path.touch()

    def record_decision(
        self,
        case_id: str,
        ai_diagnosis: Dict[str, Any],
        checker_findings: Dict[str, Any],
        human_decision: str,
        human_comment: str = "",
        edited_diagnosis: Optional[Dict[str, Any]] = None,
        is_sample: bool = False,
    ) -> Dict[str, Any]:
        """Record human review decision to JSONL audit log."""
        decision = human_decision.upper().strip()
        if decision not in {"ACCEPTED", "EDITED", "REJECTED"}:
            decision = "EDITED"

        final_diagnosis = ai_diagnosis.copy()
        if decision == "EDITED" and edited_diagnosis:
            final_diagnosis.update(edited_diagnosis)
        elif decision == "REJECTED":
            final_diagnosis = {
                "root_cause": "REJECTED_BY_REVIEWER",
                "notes": human_comment or "Diagnosis rejected by network engineer.",
            }

        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "case_id": case_id,
            "ai_diagnosis": ai_diagnosis,
            "confidence": ai_diagnosis.get("confidence", 0.0),
            "checker_findings": checker_findings,
            "human_decision": decision,
            "edited_diagnosis": edited_diagnosis,
            "human_comment": human_comment,
            "final_diagnosis": final_diagnosis,
            "is_sample": is_sample,
        }

        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

        return record

    def load_all_records(self) -> List[Dict[str, Any]]:
        """Load all audit records from log file."""
        if not self.log_path.exists():
            return []
        records = []
        with open(self.log_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        records.append(json.loads(line))
                    except Exception:
                        pass
        return records

    def calculate_metrics(self) -> Dict[str, Any]:
        """Calculate agreement and correction metrics across reviewed cases."""
        records = self.load_all_records()
        total_reviewed = len(records)
        if total_reviewed == 0:
            return {
                "total_reviewed": 0,
                "accepted_count": 0,
                "edited_count": 0,
                "rejected_count": 0,
                "agreement_rate": 0.0,
                "correction_rate": 0.0,
                "avg_confidence": 0.0,
            }

        accepted = sum(1 for r in records if r.get("human_decision") == "ACCEPTED")
        edited = sum(1 for r in records if r.get("human_decision") == "EDITED")
        rejected = sum(1 for r in records if r.get("human_decision") == "REJECTED")

        agreement_rate = (accepted / total_reviewed) * 100.0
        correction_rate = ((edited + rejected) / total_reviewed) * 100.0

        confidences = [r.get("confidence", 0.0) for r in records if isinstance(r.get("confidence"), (int, float))]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        return {
            "total_reviewed": total_reviewed,
            "accepted_count": accepted,
            "edited_count": edited,
            "rejected_count": rejected,
            "agreement_rate": round(agreement_rate, 2),
            "correction_rate": round(correction_rate, 2),
            "avg_confidence": round(avg_confidence, 2),
        }
