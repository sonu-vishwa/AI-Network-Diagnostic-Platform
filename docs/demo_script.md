# NetSage AI: 5-10 Minute Demonstration & Presentation Script

This script outlines the presentation flow for demonstrating NetSage AI during a project evaluation or viva.

---

## Step 1: Introduction & Problem Statement (1.5 Minutes)
- **Speaker**: "In educational labs like Cisco Packet Tracer and modern enterprise networks, junior network engineers struggle to connect symptoms to root causes across the 7 OSI layers. When a PC fails to connect, is it a shutdown sub-interface, missing NAT overload, an ACL drop, or a DHCP exhaustion?"
- **Key Takeaway**: "Pure LLMs hallucinate CLI commands that can crash production networks. NetSage AI introduces a hybrid approach: **Deterministic Python Rules + Structured AI Reasoning + Mandatory Human-in-the-Loop Approval**."

---

## Step 2: Architecture & Workflow Walkthrough (1.5 Minutes)
- **Action**: Open the **Responsible AI & Architecture** tab in the Streamlit UI.
- **Explanation**: 
  1. Data Tier: 30 structured Packet Tracer test cases in `cases.csv`.
  2. Diagnostic Core: Deterministic static rules (`src/checker.py`) that guarantee error detection for common syntax faults.
  3. AI Inference: Structured prompt enforcing strict JSON output (`prompts/diagnose_prompt.md`).
  4. Operations Gate: Network engineer review with immutable JSONL logging (`logs/audit_log.jsonl`).

---

## Step 3: Live Case Walkthrough - Case NET-001 (2 Minutes)
- **Action**: Navigate to **Network Troubleshooter** and select `NET-001` (*"PC1 cannot reach Server1 in VLAN 30"*).
- **Showcase**:
  1. Point out the symptom and topology notes.
  2. Inspect the Cisco CLI show output: `GigabitEthernet0/0.30 is administratively down`.
  3. Show the **Deterministic Rule Checker** instantly flagging the static error.
  4. Review the **AI Structured Diagnosis**: Root cause, Layer 3 classification, 98% confidence score, and remediation commands (`no shutdown`).

---

## Step 4: Human-in-the-Loop Decision & Override (2 Minutes)
- **Action**: 
  1. Demonstrate the Safety Policy banner.
  2. Select **"Approve & Accept Diagnosis"**, add an engineer note, and click **Record Decision**.
  3. Select another case, e.g., `NET-006` (Missing NAT Overload), select **"Edit Diagnosis & CLI Commands"**, and add the required `clear ip nat translation *` step.
  4. Submit the edited decision.

---

## Step 5: Dashboard Metrics & Responsible AI Audit Log (1.5 Minutes)
- **Action**: Open the **Metrics & Audit Dashboard** tab.
- **Showcase**:
  1. Explain the **AI-Human Agreement Rate** vs. **Correction Rate**.
  2. Emphasize why **Confidence does NOT equal Accuracy**.
  3. Show the audit log table reflecting the real-time decisions logged in the session.

---

## Step 6: Viva / Q&A Defense Tips
- **Q: Why not let the AI deploy commands directly?**
  - *Answer*: "AI-generated commands may contain subtle sequencing errors (e.g. applying NAT overload without negating previous mappings or forgetting to negate ACLs). Human oversight prevents catastrophic network disruptions."
- **Q: What is the role of the deterministic checker?**
  - *Answer*: "It provides non-probabilistic guarantees. If an interface status says 'administratively down', the checker flags it 100% of the time, feeding this factual baseline to the LLM."
