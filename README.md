# NetSage AI: Automated Network Diagnostic Platform

> **An AI-Assisted Cisco Packet Tracer & Network Lab Diagnostic Assistant with Mandatory Human-in-the-Loop (HITL) Verification.**

---

## 1. Project Overview

**NetSage AI** is an intelligent diagnostic assistant built for networking students, lab instructors, and junior network engineers working with Cisco IOS environments (such as Cisco Packet Tracer, GNS3, or physical hardware). 

When a network issue occurs—such as a PC unable to reach a default gateway or an inter-VLAN routing failure—engineers often struggle to isolate the root cause across the 7 OSI layers. NetSage AI bridges this gap using a **hybrid diagnostic framework**:
1. **Deterministic Static Analysis**: Instant rule checks that detect known configuration errors (shutdown sub-interfaces, missing NAT overload keywords, gateway subnet boundary violations, duplicate IPs).
2. **Structured LLM Inference**: Evidence-grounded AI prompt synthesis outputting strict JSON schemas with root cause, OSI layer classification, confidence ratings, and proposed remediation commands.
3. **Mandatory Human-in-the-Loop Approval Gate**: Strict safety enforcement preventing automatic deployment of AI-generated CLI commands to network devices, with full decision auditing.

---

## 2. Key Features

- 📂 **30 Multi-Layer Scenarios**: Covers VLANs, Trunks, Default Gateways, DHCP scopes, DNS, OSPF routing, Extended ACLs, Dynamic/Static NAT, and Wireless authentication.
- ⚙️ **Deterministic Rule Checker (`src/checker.py`)**: Non-probabilistic regular expression validation catching 20+ common Cisco IOS misconfigurations.
- 🤖 **Provider-Agnostic LLM Engine (`src/llm_client.py`)**: Supports OpenAI-compatible endpoints or an offline, zero-dependency **Mock / Demo mode**.
- 🛡️ **Interactive Streamlit Operations Dashboard (`app.py`)**: Real-time diagnostic viewer with side-by-side CLI logs, rule warnings, AI reasoning, and decision forms (`Accept`, `Edit`, `Reject`).
- 📜 **Immutable JSONL Audit Logging (`logs/audit_log.jsonl`)**: Tracks all engineer overrides, feedback, and calculates live **AI-Human Agreement Rates**.
- 🧪 **Comprehensive Pytest Suite**: 20 unit tests covering checkers, parsers, schema validators, and audit logging.

---

## 3. Project Directory Structure

```text
netsage-ai/
├── app.py                     # Streamlit operations & metrics dashboard
├── engine.py                  # Core diagnostic pipeline orchestrator
├── requirements.txt           # Python dependencies (Streamlit, Pandas, Pydantic, Pytest)
├── README.md                  # System documentation & setup guide
├── .env.example               # Environment variables template
├── .gitignore                 # Git ignore rules
│
├── data/
│   └── cases.csv              # Starter dataset with 30 Packet Tracer cases
│
├── prompts/
│   ├── diagnose_prompt.md     # Production system prompt with JSON schema
│   └── examples.md            # Few-shot diagnostic examples
│
├── src/
│   ├── __init__.py            # Package initializer
│   ├── checker.py             # Deterministic rule engine
│   ├── parser.py              # Cisco IOS show-output regex parser
│   ├── llm_client.py          # LLM abstraction (OpenAI / Mock fallback)
│   ├── diagnosis.py           # Pydantic schema validation & normalization
│   ├── audit.py               # Audit trail recorder & metrics engine
│   └── utils.py               # Shared utility routines & path resolvers
│
├── docs/
│   ├── architecture.md        # Detailed multi-tier architectural specification
│   ├── model_audit_log.md     # Responsible AI log & 5+ human override cases
│   ├── test_plan.md           # Testing strategy & test suite documentation
│   └── demo_script.md         # 5-10 minute viva / presentation script
│
├── tests/
│   ├── test_checker.py        # Deterministic check unit tests
│   ├── test_parser.py         # CLI parser unit tests
│   ├── test_diagnosis.py      # Schema validation unit tests
│   └── test_audit.py          # Audit logging & metrics unit tests
│
└── logs/
    └── audit_log.jsonl        # JSONL audit log of all human reviews
```

---

## 4. System Architecture

```text
+-------------------------------------------------------------------------+
|                                DATA TIER                                |
|  - data/cases.csv (30 Scenarios)        - .env Environment Variables    |
+-------------------------------------------------------------------------+
                                     │
                                     ▼
+-------------------------------------------------------------------------+
|                          DIAGNOSTIC CORE ENGINE                         |
|  - src/parser.py (Cisco CLI Parser)     - src/checker.py (Static Rules) |
|  - prompts/diagnose_prompt.md           - engine.py (Pipeline Glue)     |
+-------------------------------------------------------------------------+
                                     │
                                     ▼
+-------------------------------------------------------------------------+
|                           LLM INFERENCE LAYER                           |
|  - src/llm_client.py (OpenAI / Mock)    - src/diagnosis.py (Pydantic)   |
+-------------------------------------------------------------------------+
                                     │
                                     ▼
+-------------------------------------------------------------------------+
|                     HUMAN-IN-THE-LOOP (HITL) GATE                       |
|  - app.py (Streamlit UI)                - Review Gate: Accept/Edit/Rej  |
+-------------------------------------------------------------------------+
                                     │
                                     ▼
+-------------------------------------------------------------------------+
|                          AUDIT & METRICS LAYER                          |
|  - logs/audit_log.jsonl                 - src/audit.py (Agreement Rate) |
+-------------------------------------------------------------------------+
```

---

## 5. Installation & Setup

### 5.1 Prerequisites
- **Python 3.10+** (Tested on Python 3.12 / 3.14)
- Pip package manager

### 5.2 Create Virtual Environment

**Windows PowerShell:**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 5.3 Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 6. Environment Configuration

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Configuration parameters:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `NETSAGE_MODE` | `mock` | Set to `mock` for offline demonstration or `live` for LLM API calls. |
| `NETSAGE_LLM_API_KEY` | `""` | API key for OpenAI-compatible endpoint (required if mode is `live`). |
| `NETSAGE_LLM_MODEL` | `gpt-3.5-turbo` | LLM model identifier. |
| `NETSAGE_LLM_BASE_URL` | `https://api.openai.com/v1` | Base API URL for LLM provider. |

> [!NOTE]
> NetSage AI runs in **Offline Mock Mode** by default. No external API key is required to explore all features, diagnose cases, or run the UI.

---

## 7. Running the Application & Deployment

### 7.1 Vercel Serverless Deployment (FastAPI)
NetSage AI includes a dedicated Vercel entrypoint and `vercel.json` routing configuration:
- **Vercel Entrypoint**: [`api/index.py`](file:///api/index.py) exporting top-level `app` and `handler`.
- **Root Entrypoint**: [`app.py`](file:///app.py) exporting top-level `app` and `handler`.
- **Vercel Config**: [`vercel.json`](file:///vercel.json).

To test the FastAPI server locally:
```bash
uvicorn app:app --reload --port 8000
```
Visit `http://localhost:8000` for the interactive dashboard, or `http://localhost:8000/docs` for interactive Swagger API documentation.

### 7.2 Streamlit Operations Dashboard
To run the Streamlit UI locally:
```bash
streamlit run streamlit_app.py
```
Open `http://localhost:8501` in your web browser.

### 7.3 Running Unit Tests
```bash
pytest -v
```


---

## 8. Human-in-the-Loop (HITL) Review Protocol

NetSage AI adheres to strict safety boundaries for network environments:

1. **Review Diagnosis**: The engineer reviews the reported symptom, verbatim Cisco CLI output, static checker flags, and AI diagnosis.
2. **Action Gate**:
   - **Accept**: The diagnosis and CLI fix match topology specifications. Approved for manual lab application.
   - **Edit**: The engineer modifies the root cause, adjusts CLI commands (e.g. adding missing `clear` or negation commands), and adds notes.
   - **Reject**: The AI produced an inaccurate diagnosis or unsafe remediation. Flagged as a false positive.
3. **Audit Recording**: The decision is saved to `logs/audit_log.jsonl`.

### Agreement Rate Formulas
- **Agreement Rate (%)**:
  $$\text{Agreement Rate} = \frac{\text{Accepted Cases}}{\text{Total Reviewed Cases}} \times 100$$
- **Correction Rate (%)**:
  $$\text{Correction Rate} = \frac{\text{Edited Cases} + \text{Rejected Cases}}{\text{Total Reviewed Cases}} \times 100$$

---

## 9. Responsible AI & Safety Disclaimers

1. **Synthetic Starter Dataset**: The starter cases in `data/cases.csv` are marked `SYNTHETIC_STARTER`. While based on standard Cisco CCNA lab scenarios, physical hardware/Packet Tracer verification is logged via human reviews.
2. **No Blind Execution**: Under no circumstances should AI-generated Cisco IOS commands be piped directly to live production network equipment.
3. **Statistical Confidence vs. Truth**: AI confidence scores represent token probability metrics, NOT verified network topology state. Human oversight remains mandatory.

---

## 10. Limitations & Future Roadmap

- **Current Limitations**:
  - Live API mode requires an internet connection; offline mode utilizes synthetic case ground-truth mappings.
  - Show output parser is tuned for Cisco IOS CLI syntax; Junos/Arista support requires extended regex dictionaries.
- **Future Enhancements**:
  - Direct integration with Cisco Packet Tracer `.pka` assessment files.
  - Automated topology graph visualization using NetworkX.
  - Dynamic ACL syntax validator checking rule order and wildcard mask overlap before human approval.
