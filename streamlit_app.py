"""NetSage AI: Streamlit Operations Dashboard.

Interactive Streamlit interface for local evaluation and demonstration.
Run with: streamlit run streamlit_app.py
"""

import streamlit as st
import pandas as pd
from engine import NetSageEngine
from src.audit import AuditLogger
from src.llm_client import LLMClient
from src.utils import DATA_DIR, LOGS_DIR

st.set_page_config(
    page_title="NetSage AI - Network Troubleshooter",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for styling
st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.05rem;
        color: #475569;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background-color: #F8FAFC;
        border-radius: 8px;
        padding: 12px;
        border: 1px solid #E2E8F0;
    }
    .badge-error {
        background-color: #FEE2E2;
        color: #991B1B;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-warning {
        background-color: #FEF3C7;
        color: #92400E;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-clean {
        background-color: #DCFCE7;
        color: #166534;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .stCodeBlock {
        font-family: 'Consolas', 'Courier New', monospace;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_engine() -> NetSageEngine:
    """Initialize and cache the diagnostic engine."""
    return NetSageEngine()


@st.cache_resource
def get_audit_logger() -> AuditLogger:
    """Initialize and cache the audit logger."""
    return AuditLogger()


engine = get_engine()
audit_logger = get_audit_logger()

# Sidebar Setup
st.sidebar.markdown("## 🛰️ NetSage AI")
st.sidebar.caption("Automated Network Diagnostic Assistant")

# Mode indicator
client_mode = "MOCK (Offline Mode)" if engine.llm_client.is_mock else f"LIVE API ({engine.llm_client.model})"
st.sidebar.info(f"**LLM Mode:** `{client_mode}`")

# Navigation
nav_selection = st.sidebar.radio(
    "Navigation",
    ["🔍 Network Troubleshooter", "📊 Metrics & Audit Dashboard", "📖 Responsible AI & Architecture"],
)

cases_df = engine.cases_df

if nav_selection == "🔍 Network Troubleshooter":
    st.markdown('<div class="main-title">NetSage AI: Automated Network Diagnostic Platform</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-title">AI-assisted Cisco Packet Tracer & Lab network troubleshooter with mandatory Human-in-the-Loop approval gate.</div>',
        unsafe_allow_html=True,
    )

    # Filters in sidebar
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🎯 Case Filters")
    
    concept_list = ["All"] + sorted(list(cases_df["concept_tag"].unique()))
    selected_concept = st.sidebar.selectbox("Filter by Concept Domain", concept_list)
    
    severity_list = ["All", "High", "Medium", "Low"]
    selected_severity = st.sidebar.selectbox("Filter by Severity", severity_list)

    filtered_df = cases_df.copy()
    if selected_concept != "All":
        filtered_df = filtered_df[filtered_df["concept_tag"] == selected_concept]
    if selected_severity != "All":
        filtered_df = filtered_df[filtered_df["severity"] == selected_severity]

    if filtered_df.empty:
        st.warning("No cases match the selected filters.")
        st.stop()

    case_options = [
        f"{row['case_id']} - [{row['concept_tag']}] {row['symptom'][:45]}..."
        for _, row in filtered_df.iterrows()
    ]
    selected_case_str = st.sidebar.selectbox("Select Troubleshooting Case", case_options)
    selected_case_id = selected_case_str.split(" - ")[0].strip()

    # Diagnostic Execution
    with st.spinner("Analyzing Cisco CLI evidence and running deterministic checks..."):
        diag_result = engine.diagnose_case(selected_case_id)

    if diag_result.get("status") == "ERROR":
        st.error(diag_result.get("error_message"))
        st.stop()

    case = diag_result["case"]
    checker_findings = diag_result["checker_findings"]
    ai_diag = diag_result["ai_diagnosis"]

    # Top Case Banner
    col_top1, col_top2, col_top3, col_top4 = st.columns([1.5, 1.5, 1, 1.2])
    with col_top1:
        st.markdown(f"**Case ID:** `{case.get('case_id')}`")
        st.markdown(f"**Concept:** `{case.get('concept_tag')}`")
    with col_top2:
        st.markdown(f"**Severity:** `{case.get('severity')}`")
        st.markdown(f"**OSI Layer:** `{ai_diag.get('osi_layer')}`")
    with col_top3:
        st.markdown(f"**Dataset Status:**")
        st.caption(f"`{case.get('validation_status', 'SYNTHETIC_STARTER')}`")
    with col_top4:
        conf_val = float(ai_diag.get("confidence", 0.0))
        st.markdown(f"**AI Confidence:** `{conf_val * 100:.0f}%`")
        st.progress(conf_val)

    st.markdown("---")

    # Layout: Two Columns (Left: Problem Context & Show outputs, Right: Static Checker & AI Diagnosis)
    col_left, col_right = st.columns([1, 1.2])

    with col_left:
        st.markdown("### 📋 Reported Case Details")
        st.info(f"**Symptom:**\n\n{case.get('symptom')}")
        st.markdown(f"**Topology Context:**\n\n{case.get('topology_note')}")

        st.markdown("### 📟 Cisco IOS CLI `show` Outputs & Logs")
        st.code(case.get("show_outputs"), language="text")

    with col_right:
        st.markdown("### ⚙️ Deterministic Rule Checker")
        chk_status = checker_findings.get("status")
        if chk_status == "ERRORS_DETECTED":
            st.markdown(
                f'<span class="badge-error">⚠️ {checker_findings.get("error_count")} Static Error(s) Flagged</span>',
                unsafe_allow_html=True,
            )
            for err in checker_findings.get("errors", []):
                st.error(f"**[{err.get('type')}] on `{err.get('interface')}`:** {err.get('message')}\n\n*Evidence:* `{err.get('evidence')}`")
        elif chk_status == "WARNINGS_DETECTED":
            st.markdown(
                f'<span class="badge-warning">⚡ {checker_findings.get("warning_count")} Static Warning(s)</span>',
                unsafe_allow_html=True,
            )
            for warn in checker_findings.get("warnings", []):
                st.warning(f"**[{warn.get('type')}] on `{warn.get('interface')}`:** {warn.get('message')}")
        else:
            st.markdown('<span class="badge-clean">✅ No Static Anomalies Detected</span>', unsafe_allow_html=True)

        st.markdown("### 🧠 AI Structured Diagnosis")
        st.success(f"**Root Cause:**\n\n{ai_diag.get('root_cause')}")

        st.markdown("**Evidence Citations:**")
        for ev in ai_diag.get("evidence", []):
            st.markdown(f"- 🔎 `{ev}`")

        st.markdown(f"**Recommended Verification Command:**")
        st.code(ai_diag.get("next_command"), language="bash")

        st.markdown("**Proposed Remediation CLI Commands:**")
        fix_code = "\n".join(ai_diag.get("fix_steps", []))
        st.code(fix_code, language="cisco")

        st.caption(f"🛡️ **Safety Advisory:** {ai_diag.get('safety_note')}")

    # Human-in-the-loop Approval Section
    st.markdown("---")
    st.markdown("## 🛡️ Human-in-the-Loop (HITL) Decision Gate")
    st.warning(
        "⚠️ **SAFETY POLICY**: Automatic deployment of AI-generated configuration to active network devices is prohibited. "
        "Every diagnosis must be reviewed and approved by a network engineer prior to manual lab execution."
    )

    action_mode = st.radio(
        "Select Human Review Action:",
        ["✅ Approve & Accept Diagnosis", "✏️ Edit Diagnosis & CLI Commands", "❌ Reject (Flag False Positive)"],
        horizontal=True,
    )

    with st.form("human_review_form"):
        reviewer_comment = st.text_input(
            "Engineer Notes / Justification:",
            placeholder="e.g., Verified in Packet Tracer topology, sub-interface command matches lab specification.",
        )

        edited_payload = None
        if action_mode == "✏️ Edit Diagnosis & CLI Commands":
            st.markdown("#### ✏️ Modify AI Output Before Deployment Approval")
            e_root = st.text_input("Edited Root Cause:", value=ai_diag.get("root_cause"))
            e_next = st.text_input("Edited Next Command:", value=ai_diag.get("next_command"))
            e_fix = st.text_area(
                "Edited CLI Fix Steps (one per line):",
                value="\n".join(ai_diag.get("fix_steps", [])),
                height=120,
            )
            edited_payload = {
                "root_cause": e_root,
                "next_command": e_next,
                "fix_steps": [s.strip() for s in e_fix.split("\n") if s.strip()],
            }

        submit_decision = st.form_submit_button("Record Decision & Log Action", type="primary")

        if submit_decision:
            decision_tag = "ACCEPTED"
            if "Edit" in action_mode:
                decision_tag = "EDITED"
            elif "Reject" in action_mode:
                decision_tag = "REJECTED"

            record = audit_logger.record_decision(
                case_id=case.get("case_id"),
                ai_diagnosis=ai_diag,
                checker_findings=checker_findings,
                human_decision=decision_tag,
                human_comment=reviewer_comment,
                edited_diagnosis=edited_payload,
                is_sample=False,
            )

            st.balloons()
            st.success(
                f"🎉 Decision successfully recorded! **Action:** `{decision_tag}` for Case `{case.get('case_id')}`. "
                f"Audit entry logged to `logs/audit_log.jsonl`."
            )

elif nav_selection == "📊 Metrics & Audit Dashboard":
    st.markdown('<div class="main-title">NetSage AI: Audit & Metrics Dashboard</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-title">Responsible AI monitoring, AI vs Human agreement rates, and full audit logs.</div>',
        unsafe_allow_html=True,
    )

    metrics = audit_logger.calculate_metrics()
    records = audit_logger.load_all_records()

    # KPI Top Bar
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Total Cases in Dataset", len(cases_df))
    k2.metric("Total Reviews Logged", metrics["total_reviewed"])
    k3.metric("AI-Human Agreement", f"{metrics['agreement_rate']}%")
    k4.metric("Human Correction Rate", f"{metrics['correction_rate']}%")
    k5.metric("Avg AI Confidence", f"{metrics['avg_confidence'] * 100:.1f}%")

    st.markdown("---")

    # Visualizations
    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        st.markdown("### 📊 Troubleshooting Cases by Concept Domain")
        concept_counts = cases_df["concept_tag"].value_counts().reset_index()
        concept_counts.columns = ["Concept", "Count"]
        st.bar_chart(concept_counts.set_index("Concept"))

    with col_chart2:
        st.markdown("### ⚖️ Human Review Decision Distribution")
        decision_data = pd.DataFrame({
            "Decision": ["Accepted", "Edited", "Rejected"],
            "Count": [metrics["accepted_count"], metrics["edited_count"], metrics["rejected_count"]],
        })
        st.bar_chart(decision_data.set_index("Decision"))

    st.markdown("---")
    st.markdown("### 📜 Model Audit Trail (`logs/audit_log.jsonl`)")
    
    if records:
        flat_records = []
        for r in records:
            flat_records.append({
                "Timestamp": r.get("timestamp"),
                "Case ID": r.get("case_id"),
                "Human Decision": r.get("human_decision"),
                "AI Confidence": f"{r.get('confidence', 0.0) * 100:.0f}%",
                "Reviewer Comment": r.get("human_comment") or "N/A",
                "Sample Log": "Yes (Demo)" if r.get("is_sample") else "No (Live)",
            })
        st.dataframe(pd.DataFrame(flat_records), use_container_width=True)
    else:
        st.info("No audit records found.")

elif nav_selection == "📖 Responsible AI & Architecture":
    st.markdown('<div class="main-title">Responsible AI & System Architecture</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-title">Transparency, Safety Policies, and Multi-Tier Architectural Design.</div>',
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("### 🛡️ Responsible AI Principles in NetSage")
        st.markdown(
            """
            1. **Mandatory Human-in-the-Loop (HITL)**:
               - AI suggestions are strictly advisory. No Cisco CLI commands are auto-executed.
               - Every remediation step requires explicit engineer review (`Accept`, `Edit`, or `Reject`).
            2. **Separation of Confidence vs. Accuracy**:
               - Model confidence reflects statistical certainty based on prompt tokens, NOT true network validity.
               - Accuracy is measured exclusively via human-reviewed agreement rates.
            3. **Evidence-Grounded Inference**:
               - NetSage AI forces prompt output to cite verbatim lines from Cisco `show` outputs.
               - Hallucinated configuration statements are suppressed.
            4. **Immutable Audit Trail**:
               - All human edits, rejections, and acceptances are logged to `logs/audit_log.jsonl` for continuous model evaluation.
            """
        )

    with col_b:
        st.markdown("### 🏗️ 4-Tier Architecture Overview")
        st.markdown(
            """
            - **Tier 1: Data Tier**
              - `data/cases.csv` containing 30 multi-layer Packet Tracer scenarios.
            - **Tier 2: Diagnostic Core**
              - `src/checker.py`: Deterministic rule verification.
              - `src/parser.py`: Resilient regex parser for Cisco show commands.
            - **Tier 3: LLM Inference Layer**
              - `src/llm_client.py`: OpenAI API abstraction with offline mock fallback.
              - `prompts/diagnose_prompt.md`: Structured JSON schema prompt.
            - **Tier 4: Operations & Audit Gate**
              - Streamlit dashboard (`app.py`), JSONL audit logger (`src/audit.py`).
            """
        )

    st.markdown("---")
    st.markdown("### 🔬 System Flowchart")
    st.markdown(
        """
        ```text
        [Operator Selects Case] ──> [Deterministic Checker (src/checker.py)]
                                              │
                                              ├──> Flagged Errors (Sub-if down, ACL deny, etc.)
                                              │
                                              ▼
                                   [LLM Inference / Mock Mode]
                                              │
                                              ▼
                                   [Structured JSON Output]
                                              │
                                              ▼
                                   [Human Review Gate: Accept / Edit / Reject]
                                              │
                                              ▼
                                   [Audit Record Saved (logs/audit_log.jsonl)]
        ```
        """
    )
