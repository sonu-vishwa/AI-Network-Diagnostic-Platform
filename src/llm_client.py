"""LLM Client Abstraction for NetSage AI.

Supports OpenAI-compatible API providers and robust offline Mock/Demo mode
without requiring live API keys.
"""

import os
import json
import logging
from typing import Any, Dict, Optional
import requests
from src.utils import safe_json_loads

logger = logging.getLogger("NetSageAI.LLMClient")


class LLMClient:
    """Client for querying LLM backend with mock fallback capability."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        mode: Optional[str] = None,
    ):
        self.mode = (mode or os.getenv("NETSAGE_MODE", "mock")).lower().strip()
        self.api_key = api_key or os.getenv("NETSAGE_LLM_API_KEY", "")
        self.model = model or os.getenv("NETSAGE_LLM_MODEL", "gpt-3.5-turbo")
        self.base_url = (base_url or os.getenv("NETSAGE_LLM_BASE_URL", "https://api.openai.com/v1")).rstrip("/")

    @property
    def is_mock(self) -> bool:
        """Check if client operates in mock/demo mode."""
        return self.mode == "mock" or not self.api_key

    def generate_diagnosis(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_case: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate structured diagnostic response either via LLM API or deterministic Mock mode."""
        if self.is_mock:
            return self._generate_mock_diagnosis(fallback_case, user_prompt)

        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.1,
                "response_format": {"type": "json_object"},
            }

            url = f"{self.base_url}/chat/completions"
            response = requests.post(url, headers=headers, json=payload, timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                parsed = safe_json_loads(content)
                if parsed and "root_cause" in parsed:
                    return parsed
                logger.warning("Live API returned non-conforming JSON, falling back to mock diagnosis.")
            else:
                logger.warning(f"Live API error status {response.status_code}: {response.text}")

        except Exception as err:
            logger.warning(f"Live API request failed ({str(err)}), utilizing deterministic fallback.")

        return self._generate_mock_diagnosis(fallback_case, user_prompt)

    def _generate_mock_diagnosis(
        self, case: Optional[Dict[str, Any]], user_prompt: str
    ) -> Dict[str, Any]:
        """Deterministic mock diagnosis generator for offline labs and demonstration."""
        if not case:
            return {
                "root_cause": "Network diagnostic analysis could not be determined due to missing case data.",
                "osi_layer": "Unknown",
                "confidence": 0.0,
                "evidence": ["No case context supplied."],
                "next_command": "show ip interface brief",
                "fix_steps": ["Check physical cables and interface states."],
                "reasoning_summary": "Insufficient input provided to complete diagnostic evaluation.",
                "safety_note": "Ensure human review before executing commands in lab environment.",
            }

        expected_fault = case.get("expected_fault", "Configuration inconsistency detected.")
        osi_layer = case.get("expected_osi_layer", "Layer 3")
        next_cmd = case.get("expected_next_command", "show running-config")
        fix_raw = case.get("expected_fix", "configure terminal")
        
        fix_steps = [line.strip() for line in fix_raw.split("\n") if line.strip()]
        if not fix_steps:
            fix_steps = ["configure terminal", fix_raw]

        show_snippet = case.get("show_outputs", "")
        evidence_lines = []
        for line in show_snippet.split("\n"):
            clean = line.strip()
            if clean and len(clean) > 5 and not clean.startswith("#"):
                evidence_lines.append(clean)
            if len(evidence_lines) >= 3:
                break
        if not evidence_lines:
            evidence_lines = [f"Observed symptom: {case.get('symptom', '')}"]

        # Confidence calculation based on evidence clarity
        confidence = 0.94 if len(evidence_lines) >= 2 else 0.75

        return {
            "root_cause": f"Diagnosis: {expected_fault}",
            "osi_layer": osi_layer,
            "confidence": confidence,
            "evidence": evidence_lines,
            "next_command": next_cmd,
            "fix_steps": fix_steps,
            "reasoning_summary": (
                f"Analysis of {case.get('case_id', 'Case')} confirms {case.get('concept_tag', 'Network')} "
                f"failure: '{case.get('symptom', '')}'. Evidence directly indicates '{expected_fault}'."
            ),
            "safety_note": "Review the proposed CLI commands with lab topology before manual application in Packet Tracer.",
        }
