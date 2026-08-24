"""NetSage AI Diagnostic Orchestration Engine.

Glues together dataset retrieval, deterministic rule checking, LLM prompt assembly,
and schema validation into an end-to-end diagnostic workflow.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
import pandas as pd

from src.audit import AuditLogger
from src.checker import NetworkRuleChecker
from src.diagnosis import validate_and_normalize_diagnosis
from src.llm_client import LLMClient
from src.utils import DATA_DIR, PROMPTS_DIR


class NetSageEngine:
    """Core diagnostic pipeline orchestrator for NetSage AI."""

    def __init__(
        self,
        cases_csv_path: Optional[Path] = None,
        llm_client: Optional[LLMClient] = None,
        audit_logger: Optional[AuditLogger] = None,
    ):
        self.cases_csv_path = cases_csv_path or (DATA_DIR / "cases.csv")
        self.llm_client = llm_client or LLMClient()
        self.audit_logger = audit_logger or AuditLogger()
        self.cases_df: Optional[pd.DataFrame] = None
        self.load_cases()

    def load_cases(self) -> pd.DataFrame:
        """Load troubleshooting cases from CSV."""
        if not self.cases_csv_path.exists():
            raise FileNotFoundError(f"Cases dataset not found at {self.cases_csv_path}")
        self.cases_df = pd.read_csv(self.cases_csv_path, dtype=str).fillna("")
        return self.cases_df

    def get_case(self, case_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific case dictionary by Case ID."""
        if self.cases_df is None or self.cases_df.empty:
            self.load_cases()
        matched = self.cases_df[self.cases_df["case_id"] == case_id]
        if matched.empty:
            return None
        return matched.iloc[0].to_dict()

    def _load_prompt_template(self) -> str:
        """Load diagnosis system prompt template from file."""
        prompt_file = PROMPTS_DIR / "diagnose_prompt.md"
        if prompt_file.exists():
            with open(prompt_file, "r", encoding="utf-8") as f:
                return f.read()
        return "You are NetSage AI network troubleshooter. Return valid JSON diagnosis."

    def build_user_prompt(self, case: Dict[str, Any], checker_findings: Dict[str, Any]) -> str:
        """Construct structured user prompt containing case evidence and static checker findings."""
        errors_summary = "\n".join(
            [f"- [{e.get('type')}] {e.get('interface')}: {e.get('message')}" for e in checker_findings.get("errors", [])]
        ) or "None detected."

        warnings_summary = "\n".join(
            [f"- [{w.get('type')}] {w.get('interface')}: {w.get('message')}" for w in checker_findings.get("warnings", [])]
        ) or "None detected."

        return f"""
Analyze the following Cisco network troubleshooting case:

### CASE METADATA
- Case ID: {case.get('case_id')}
- Concept Domain: {case.get('concept_tag')}
- Severity: {case.get('severity')}
- Reported Symptom: {case.get('symptom')}
- Topology Notes: {case.get('topology_note')}

### CISCO SHOW COMMAND OUTPUTS & LOGS
```text
{case.get('show_outputs')}
```

### DETERMINISTIC RULE CHECKER FINDINGS
- Status: {checker_findings.get('status')}
- Static Errors:
{errors_summary}
- Static Warnings:
{warnings_summary}

Based on this evidence, produce the structured JSON diagnosis.
"""

    def diagnose_case(self, case_id: str) -> Dict[str, Any]:
        """Execute complete diagnostic evaluation for a given Case ID."""
        case = self.get_case(case_id)
        if not case:
            return {
                "status": "ERROR",
                "error_message": f"Case ID '{case_id}' was not found in dataset.",
            }

        # 1. Run Deterministic Rule Checker
        checker = NetworkRuleChecker(
            show_output=case.get("show_outputs", ""),
            topology_note=case.get("topology_note", ""),
            symptom=case.get("symptom", ""),
            concept_tag=case.get("concept_tag", ""),
        )
        checker_findings = checker.run_all_checks()

        # 2. Assemble Prompts
        system_prompt = self._load_prompt_template()
        user_prompt = self.build_user_prompt(case, checker_findings)

        # 3. Query LLM / Mock Provider
        raw_response = self.llm_client.generate_diagnosis(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            fallback_case=case,
        )

        # 4. Validate & Normalize Output Schema
        normalized_diagnosis = validate_and_normalize_diagnosis(raw_response, case_context=case)

        return {
            "status": "SUCCESS",
            "case_id": case_id,
            "case": case,
            "checker_findings": checker_findings,
            "ai_diagnosis": normalized_diagnosis,
            "llm_mode": "MOCK" if self.llm_client.is_mock else "LIVE_API",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
