# NetSage AI: System Architecture

NetSage AI is an AI-assisted network troubleshooting platform designed for Cisco Packet Tracer and lab networking environments. It combines deterministic static pattern analysis, structured LLM prompt reasoning, and a mandatory Human-in-the-Loop (HITL) approval gate.

---

## 1. Architectural Tiers

```mermaid
flowchart TD
    subgraph Tier1["Tier 1: Data Tier"]
        CSV[("cases.csv (30 Scenarios)")]
        Env[".env / Environment Variables"]
    end

    subgraph Tier2["Tier 2: Diagnostic Core"]
        Parser["Cisco CLI Parser (src/parser.py)"]
        Checker["Deterministic Rule Engine (src/checker.py)"]
        PromptTpl["Prompt Templates (prompts/diagnose_prompt.md)"]
    end

    subgraph Tier3["Tier 3: LLM Inference Layer"]
        Orchestrator["Engine Orchestrator (engine.py)"]
        LLMClient["LLM Client / Mock Fallback (src/llm_client.py)"]
        SchemaValidator["Schema Validator (src/diagnosis.py)"]
    end

    subgraph Tier4["Tier 4: HITL Operations & Audit Gate"]
        Dashboard["Streamlit UI (app.py)"]
        ReviewGate["Human Decision Gate (Accept / Edit / Reject)"]
        AuditLog[("Audit Trail (logs/audit_log.jsonl)")]
        Metrics["Metrics & Agreement Analytics"]
    end

    CSV --> Orchestrator
    Env --> LLMClient
    Orchestrator --> Parser
    Parser --> Checker
    Checker --> Orchestrator
    PromptTpl --> Orchestrator
    Orchestrator --> LLMClient
    LLMClient --> SchemaValidator
    SchemaValidator --> Dashboard
    Checker --> Dashboard
    Dashboard --> ReviewGate
    ReviewGate --> AuditLog
    AuditLog --> Metrics
```

---

## 2. Component Details

### 2.1 Tier 1: Data Tier
- **`data/cases.csv`**: Contains at least 30 synthetic network troubleshooting scenarios covering VLANs, Default Gateways, DHCP, DNS, OSPF/Routing, ACLs, NAT, and Wireless.
- **Attributes**: `case_id`, `symptom`, `topology_note`, `concept_tag`, `severity`, `show_outputs`, `expected_fault`, `expected_osi_layer`, `expected_next_command`, `expected_fix`, `validation_status`.

### 2.2 Tier 2: Diagnostic Core
- **`src/parser.py`**: Safe regex extraction of Cisco IOS show commands (interfaces, IP configurations, trunking status, access VLANs, ACL rules, NAT bindings, DHCP pools, DNS settings, OSPF timers, and syslog messages).
- **`src/checker.py`**: Purely deterministic rules evaluating static misconfigurations without using LLMs (e.g. shutdown sub-interfaces, missing NAT overload keyword, duplicate IPs, gateway subnet boundaries).

### 2.3 Tier 3: LLM Inference Layer
- **`engine.py`**: Orchestrates case loading, deterministic analysis, prompt formatting, and diagnostic response assembly.
- **`src/llm_client.py`**: Provider abstraction supporting OpenAI-compatible endpoints or an offline, zero-dependency `Mock` mode.
- **`src/diagnosis.py`**: Pydantic validation enforcing the schema (`root_cause`, `osi_layer`, `confidence`, `evidence`, `next_command`, `fix_steps`, `reasoning_summary`, `safety_note`).

### 2.4 Tier 4: Human-in-the-Loop & Audit
- **`app.py`**: Streamlit-based operations dashboard for network operators.
- **`src/audit.py`**: Immutable JSON Lines record (`logs/audit_log.jsonl`) tracking every human decision (`ACCEPTED`, `EDITED`, `REJECTED`) and computing agreement rate metrics.

---

## 3. Human-in-the-Loop (HITL) Workflow

1. Operator selects a troubleshooting scenario.
2. System displays symptoms, topology notes, and verbatim Cisco show outputs.
3. Deterministic checker flags immediate static anomalies.
4. AI diagnoses root cause, OSI layer, confidence score, evidence citations, next verification command, and proposed Cisco CLI fix.
5. **Operator Decision Gate**:
   - **Accept**: Operator verifies evidence and approves remediation for manual lab deployment.
   - **Edit**: Operator alters CLI commands, root cause, or adds notes before approval.
   - **Reject**: Operator marks diagnosis as incorrect or misleading, noting justification.
6. The decision is timestamped and recorded in `logs/audit_log.jsonl`.
