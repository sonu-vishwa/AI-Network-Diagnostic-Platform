"""Vercel Serverless Entrypoint for NetSage AI.

Exposes ASGI `app` and `handler` variables for Vercel Python Runtime.
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
import os
import json
from pathlib import Path

from engine import NetSageEngine
from src.audit import AuditLogger
from src.utils import DATA_DIR, LOGS_DIR

# Vercel looks for this exact top-level variable name: `app` or `handler`
app = FastAPI(
    title="NetSage AI: Automated Network Diagnostic Platform",
    description="Cisco Packet Tracer AI troubleshooting engine with deterministic rule checking and human review gate.",
    version="1.0.0",
)

# Alias for Vercel serverless handler compatibility
handler = app

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = NetSageEngine()
audit_logger = AuditLogger()


class ReviewSubmission(BaseModel):
    case_id: str
    decision: str = Field(..., description="ACCEPTED, EDITED, or REJECTED")
    comment: Optional[str] = ""
    edited_diagnosis: Optional[Dict[str, Any]] = None


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "NetSage AI",
        "llm_mode": "MOCK" if engine.llm_client.is_mock else "LIVE_API",
        "model": engine.llm_client.model,
    }


@app.get("/api/cases")
def list_cases(
    concept: Optional[str] = Query(None, description="Filter by concept"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
):
    df = engine.cases_df.copy()
    if concept and concept != "All":
        df = df[df["concept_tag"].str.lower() == concept.lower()]
    if severity and severity != "All":
        df = df[df["severity"].str.lower() == severity.lower()]
    return {
        "total": len(df),
        "cases": df.to_dict(orient="records"),
    }


@app.get("/api/cases/{case_id}")
def get_case_detail(case_id: str):
    case = engine.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")
    return case


@app.post("/api/diagnose/{case_id}")
def run_diagnosis(case_id: str):
    res = engine.diagnose_case(case_id)
    if res.get("status") == "ERROR":
        raise HTTPException(status_code=404, detail=res.get("error_message"))
    return res


@app.post("/api/review")
def submit_review(payload: ReviewSubmission):
    case = engine.get_case(payload.case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {payload.case_id} not found.")

    diag_result = engine.diagnose_case(payload.case_id)
    record = audit_logger.record_decision(
        case_id=payload.case_id,
        ai_diagnosis=diag_result["ai_diagnosis"],
        checker_findings=diag_result["checker_findings"],
        human_decision=payload.decision,
        human_comment=payload.comment or "",
        edited_diagnosis=payload.edited_diagnosis,
        is_sample=False,
    )
    return {
        "status": "RECORDED",
        "message": f"Decision {payload.decision} logged for case {payload.case_id}",
        "record": record,
    }


@app.get("/api/audit")
def get_audit_logs():
    records = audit_logger.load_all_records()
    return {"total": len(records), "records": records}


@app.get("/api/metrics")
def get_metrics():
    return audit_logger.calculate_metrics()


# Interactive Single-Page Dashboard for Vercel Web Deployments
@app.get("/", response_class=HTMLResponse)
def index_page():
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>NetSage AI - Automated Network Diagnostic Platform</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #0f172a;
      --card-bg: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --primary: #3b82f6;
      --primary-hover: #2563eb;
      --accent: #06b6d4;
      --success: #10b981;
      --warning: #f59e0b;
      --danger: #ef4444;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: 'Inter', sans-serif; background-color: var(--bg); color: var(--text); min-height: 100vh; display: flex; flex-direction: column; }
    header { background: rgba(30, 41, 59, 0.8); backdrop-filter: blur(8px); border-bottom: 1px solid var(--border); padding: 1rem 2rem; display: flex; justify-content: space-between; align-items: center; position: sticky; top: 0; z-index: 50; }
    .brand { display: flex; align-items: center; gap: 0.75rem; font-size: 1.25rem; font-weight: 700; color: #fff; }
    .brand-badge { background: linear-gradient(135deg, #3b82f6, #06b6d4); color: #fff; font-size: 0.7rem; padding: 0.2rem 0.5rem; border-radius: 9999px; font-weight: 600; }
    .container { max-width: 1400px; margin: 0 auto; padding: 1.5rem; width: 100%; display: grid; grid-template-columns: 320px 1fr; gap: 1.5rem; flex: 1; }
    @media (max-width: 992px) { .container { grid-template-columns: 1fr; } }
    .sidebar { background: var(--card-bg); border: 1px solid var(--border); border-radius: 12px; padding: 1.25rem; height: fit-content; display: flex; flex-direction: column; gap: 1.25rem; }
    .sidebar h3 { font-size: 0.95rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-muted); }
    .form-group { display: flex; flex-direction: column; gap: 0.4rem; }
    label { font-size: 0.85rem; font-weight: 500; color: var(--text-muted); }
    select, input, textarea { background: #0f172a; border: 1px solid var(--border); border-radius: 6px; padding: 0.6rem 0.8rem; color: #fff; font-family: inherit; font-size: 0.9rem; outline: none; }
    select:focus, input:focus, textarea:focus { border-color: var(--primary); }
    .case-list { max-height: 480px; overflow-y: auto; display: flex; flex-direction: column; gap: 0.5rem; padding-right: 4px; }
    .case-item { background: #0f172a; border: 1px solid var(--border); border-radius: 8px; padding: 0.75rem; cursor: pointer; transition: all 0.2s; font-size: 0.85rem; }
    .case-item:hover, .case-item.active { border-color: var(--primary); background: #1e3a8a33; }
    .case-item-header { display: flex; justify-content: space-between; font-weight: 600; margin-bottom: 0.25rem; }
    .main-content { display: flex; flex-direction: column; gap: 1.5rem; }
    .card { background: var(--card-bg); border: 1px solid var(--border); border-radius: 12px; padding: 1.5rem; }
    .card-title { font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem; display: flex; align-items: center; justify-content: space-between; }
    .badge { padding: 0.25rem 0.6rem; border-radius: 6px; font-size: 0.75rem; font-weight: 600; }
    .badge-high { background: #ef444422; color: #f87171; border: 1px solid #ef444444; }
    .badge-medium { background: #f59e0b22; color: #fbbf24; border: 1px solid #f59e0b44; }
    .badge-low { background: #10b98122; color: #34d399; border: 1px solid #10b98144; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    @media (max-width: 768px) { .grid-2 { grid-template-columns: 1fr; } }
    pre, code { font-family: 'JetBrains Mono', monospace; font-size: 0.85rem; }
    .code-box { background: #090d16; border: 1px solid var(--border); border-radius: 8px; padding: 1rem; overflow-x: auto; color: #38bdf8; white-space: pre-wrap; line-height: 1.4; }
    .cli-fix { color: #a7f3d0; background: #052e16; }
    .btn { background: var(--primary); color: #fff; border: none; border-radius: 6px; padding: 0.6rem 1.2rem; font-weight: 600; cursor: pointer; transition: background 0.2s; font-size: 0.9rem; }
    .btn:hover { background: var(--primary-hover); }
    .btn-success { background: var(--success); }
    .btn-warning { background: var(--warning); color: #000; }
    .btn-danger { background: var(--danger); }
    .review-actions { display: flex; gap: 0.75rem; margin-top: 1rem; flex-wrap: wrap; }
    .stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }
    .stat-card { background: #0f172a; border: 1px solid var(--border); border-radius: 8px; padding: 1rem; text-align: center; }
    .stat-val { font-size: 1.75rem; font-weight: 700; color: #fff; margin-top: 0.25rem; }
    .stat-lbl { font-size: 0.8rem; color: var(--text-muted); text-transform: uppercase; }
    .tab-bar { display: flex; gap: 1rem; border-bottom: 1px solid var(--border); margin-bottom: 1.5rem; }
    .tab-btn { background: none; border: none; color: var(--text-muted); padding: 0.5rem 1rem; cursor: pointer; font-size: 0.95rem; font-weight: 600; border-bottom: 2px solid transparent; }
    .tab-btn.active { color: var(--primary); border-bottom-color: var(--primary); }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <span>🛰️ NetSage AI</span>
      <span class="brand-badge">Vercel Ready</span>
    </div>
    <div style="display: flex; gap: 1rem; align-items: center;">
      <span style="font-size: 0.85rem; color: var(--text-muted);" id="engine-status">Engine: Loading...</span>
      <a href="/docs" target="_blank" style="color: var(--accent); text-decoration: none; font-size: 0.85rem; font-weight: 600;">API Docs (Swagger) &rarr;</a>
    </div>
  </header>

  <div class="container">
    <div class="sidebar">
      <h3>Troubleshooting Cases</h3>
      <div class="form-group">
        <label>Filter by Concept</label>
        <select id="concept-filter" onchange="renderCaseList()">
          <option value="All">All Concepts</option>
          <option value="VLAN">VLAN</option>
          <option value="Default Gateway">Default Gateway</option>
          <option value="DHCP">DHCP</option>
          <option value="DNS">DNS</option>
          <option value="Routing">Routing</option>
          <option value="ACL">ACL</option>
          <option value="NAT">NAT</option>
          <option value="Wireless">Wireless</option>
        </select>
      </div>
      <div class="case-list" id="cases-container">
        <!-- Rendered dynamically -->
      </div>
    </div>

    <div class="main-content">
      <div class="tab-bar">
        <button class="tab-btn active" onclick="switchTab('diagnostic-tab')">🔍 Diagnostic Workspace</button>
        <button class="tab-btn" onclick="switchTab('metrics-tab')">📊 Metrics & Responsible AI</button>
      </div>

      <div id="diagnostic-tab">
        <div class="card" style="margin-bottom: 1.5rem;">
          <div class="card-title">
            <span id="case-title">Select a Case</span>
            <span id="case-badges"></span>
          </div>
          <div class="grid-2">
            <div>
              <label>Reported Symptom</label>
              <div id="case-symptom" style="margin-top: 0.25rem; font-size: 0.95rem; color: #fff; font-weight: 500;">-</div>
              <label style="margin-top: 1rem; display: block;">Topology Context</label>
              <div id="case-topology" style="margin-top: 0.25rem; font-size: 0.85rem; color: var(--text-muted);">-</div>
            </div>
            <div>
              <label>Cisco CLI Show Outputs & Logs</label>
              <div class="code-box" id="case-show" style="margin-top: 0.25rem; max-height: 180px;">-</div>
            </div>
          </div>
        </div>

        <div class="grid-2" style="margin-bottom: 1.5rem;">
          <div class="card">
            <div class="card-title">
              <span>⚙️ Deterministic Rule Checker</span>
              <span class="badge" id="checker-badge">Status</span>
            </div>
            <div id="checker-details" style="font-size: 0.85rem; display: flex; flex-direction: column; gap: 0.5rem;">
              Scanning configuration...
            </div>
          </div>

          <div class="card">
            <div class="card-title">
              <span>🧠 AI Structured Diagnosis</span>
              <span id="ai-confidence" class="badge badge-low">Confidence</span>
            </div>
            <div id="ai-root-cause" style="font-weight: 600; color: #fff; margin-bottom: 0.75rem;">-</div>
            <label>Evidence Citations</label>
            <ul id="ai-evidence" style="font-size: 0.85rem; padding-left: 1.25rem; margin-top: 0.25rem; color: var(--text-muted);"></ul>
            
            <label style="margin-top: 0.75rem; display: block;">Next Verification Command</label>
            <div class="code-box" id="ai-next-cmd" style="padding: 0.4rem 0.6rem; margin-top: 0.25rem;">-</div>

            <label style="margin-top: 0.75rem; display: block;">Proposed Remediation Steps</label>
            <div class="code-box cli-fix" id="ai-fix-steps" style="margin-top: 0.25rem;">-</div>
          </div>
        </div>

        <div class="card">
          <div class="card-title">🛡️ Mandatory Human-in-the-Loop Approval Gate</div>
          <p style="font-size: 0.85rem; color: var(--text-muted); margin-bottom: 1rem;">
            ⚠️ <strong>Safety Policy:</strong> Automatic execution of AI-generated configuration on network devices is disabled. A human network engineer must review, edit, or reject the proposed remediation.
          </p>
          <div class="form-group">
            <label>Engineer Reviewer Comments & Notes</label>
            <input type="text" id="reviewer-note" placeholder="e.g., Verified in Packet Tracer topology, sub-interface command matches lab specification.">
          </div>
          <div class="review-actions">
            <button class="btn btn-success" onclick="submitDecision('ACCEPTED')">✅ Approve & Accept Diagnosis</button>
            <button class="btn btn-warning" onclick="submitDecision('EDITED')">✏️ Edit & Record Override</button>
            <button class="btn btn-danger" onclick="submitDecision('REJECTED')">❌ Reject (Flag False Positive)</button>
          </div>
          <div id="review-feedback" style="margin-top: 1rem; font-size: 0.9rem; font-weight: 600;"></div>
        </div>
      </div>

      <div id="metrics-tab" style="display: none;">
        <div class="stat-grid">
          <div class="stat-card">
            <div class="stat-lbl">Total Cases</div>
            <div class="stat-val" id="metric-total">30</div>
          </div>
          <div class="stat-card">
            <div class="stat-lbl">Reviewed Cases</div>
            <div class="stat-val" id="metric-reviewed">0</div>
          </div>
          <div class="stat-card">
            <div class="stat-lbl">AI-Human Agreement</div>
            <div class="stat-val" id="metric-agreement">0%</div>
          </div>
          <div class="stat-card">
            <div class="stat-lbl">Correction Rate</div>
            <div class="stat-val" id="metric-correction">0%</div>
          </div>
        </div>

        <div class="card">
          <div class="card-title">📜 Immutable Audit Trail (logs/audit_log.jsonl)</div>
          <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse; font-size: 0.85rem; text-align: left;">
              <thead>
                <tr style="border-bottom: 1px solid var(--border); color: var(--text-muted);">
                  <th style="padding: 0.5rem;">Timestamp</th>
                  <th style="padding: 0.5rem;">Case ID</th>
                  <th style="padding: 0.5rem;">Decision</th>
                  <th style="padding: 0.5rem;">Confidence</th>
                  <th style="padding: 0.5rem;">Reviewer Comment</th>
                </tr>
              </thead>
              <tbody id="audit-table-body">
                <!-- Populated via JS -->
              </tbody>
            </table>
          </div>
        </div>
      </div>

    </div>
  </div>

  <script>
    let allCases = [];
    let currentCaseId = "NET-001";
    let currentDiagData = null;

    async function init() {
      try {
        const healthRes = await fetch('/api/health');
        const health = await healthRes.json();
        document.getElementById('engine-status').textContent = `Engine: ${health.service} (${health.llm_mode})`;

        const casesRes = await fetch('/api/cases');
        const data = await casesRes.json();
        allCases = data.cases;
        renderCaseList();
        loadCase(allCases[0].case_id);
        refreshMetrics();
      } catch (err) {
        console.error(err);
      }
    }

    function renderCaseList() {
      const filter = document.getElementById('concept-filter').value;
      const container = document.getElementById('cases-container');
      container.innerHTML = '';

      const filtered = filter === 'All' ? allCases : allCases.filter(c => c.concept_tag.toLowerCase() === filter.toLowerCase());
      
      filtered.forEach(c => {
        const item = document.createElement('div');
        item.className = `case-item ${c.case_id === currentCaseId ? 'active' : ''}`;
        item.onclick = () => loadCase(c.case_id);
        item.innerHTML = `
          <div class="case-item-header">
            <span>${c.case_id}</span>
            <span style="color: var(--accent);">${c.concept_tag}</span>
          </div>
          <div style="color: var(--text-muted);">${c.symptom.substring(0, 45)}...</div>
        `;
        container.appendChild(item);
      });
    }

    async function loadCase(caseId) {
      currentCaseId = caseId;
      renderCaseList();

      const caseObj = allCases.find(c => c.case_id === caseId);
      if (!caseObj) return;

      document.getElementById('case-title').textContent = `${caseObj.case_id}: ${caseObj.concept_tag}`;
      document.getElementById('case-symptom').textContent = caseObj.symptom;
      document.getElementById('case-topology').textContent = caseObj.topology_note;
      document.getElementById('case-show').textContent = caseObj.show_outputs;
      document.getElementById('case-badges').innerHTML = `
        <span class="badge badge-${caseObj.severity.toLowerCase()}">${caseObj.severity}</span>
        <span class="badge" style="background:#334155;">${caseObj.validation_status}</span>
      `;

      // Run Diagnosis
      document.getElementById('checker-details').innerHTML = 'Evaluating static rules...';
      const diagRes = await fetch(`/api/diagnose/${caseId}`, { method: 'POST' });
      currentDiagData = await diagRes.json();

      const chk = currentDiagData.checker_findings;
      const chkBadge = document.getElementById('checker-badge');
      if (chk.status === 'ERRORS_DETECTED') {
        chkBadge.className = 'badge badge-high';
        chkBadge.textContent = `${chk.error_count} Error(s) Flagged`;
        document.getElementById('checker-details').innerHTML = chk.errors.map(e => `
          <div style="background:#450a0a; border:1px solid #7f1d1d; padding:0.5rem; border-radius:6px;">
            <strong style="color:#f87171;">[${e.type}] on ${e.interface}</strong><br>
            <span>${e.message}</span>
          </div>
        `).join('');
      } else {
        chkBadge.className = 'badge badge-low';
        chkBadge.textContent = 'Clean (No Static Errors)';
        document.getElementById('checker-details').textContent = 'All deterministic syntax checks passed.';
      }

      // AI Results
      const ai = currentDiagData.ai_diagnosis;
      document.getElementById('ai-root-cause').textContent = ai.root_cause;
      document.getElementById('ai-confidence').textContent = `${Math.round(ai.confidence * 100)}% Confidence (${ai.osi_layer})`;
      
      const evList = document.getElementById('ai-evidence');
      evList.innerHTML = '';
      (ai.evidence || []).forEach(ev => {
        const li = document.createElement('li');
        li.textContent = ev;
        evList.appendChild(li);
      });

      document.getElementById('ai-next-cmd').textContent = ai.next_command || 'show running-config';
      document.getElementById('ai-fix-steps').textContent = (ai.fix_steps || []).join('\n');
      document.getElementById('review-feedback').textContent = '';
    }

    async function submitDecision(decision) {
      const comment = document.getElementById('reviewer-note').value;
      const res = await fetch('/api/review', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          case_id: currentCaseId,
          decision: decision,
          comment: comment
        })
      });
      const data = await res.json();
      const fb = document.getElementById('review-feedback');
      fb.style.color = decision === 'ACCEPTED' ? '#34d399' : (decision === 'EDITED' ? '#fbbf24' : '#f87171');
      fb.textContent = `🎉 Decision successfully recorded: ${decision} for Case ${currentCaseId}.`;
      refreshMetrics();
    }

    async function refreshMetrics() {
      const metRes = await fetch('/api/metrics');
      const met = await metRes.json();
      document.getElementById('metric-total').textContent = allCases.length || 30;
      document.getElementById('metric-reviewed').textContent = met.total_reviewed;
      document.getElementById('metric-agreement').textContent = `${met.agreement_rate}%`;
      document.getElementById('metric-correction').textContent = `${met.correction_rate}%`;

      const auditRes = await fetch('/api/audit');
      const audit = await auditRes.json();
      const tbody = document.getElementById('audit-table-body');
      tbody.innerHTML = '';
      audit.records.forEach(r => {
        const tr = document.createElement('tr');
        tr.style.borderBottom = '1px solid #1e293b';
        tr.innerHTML = `
          <td style="padding:0.5rem; color:var(--text-muted);">${r.timestamp.substring(0,19).replace('T', ' ')}</td>
          <td style="padding:0.5rem; font-weight:600;">${r.case_id}</td>
          <td style="padding:0.5rem;"><span class="badge badge-${r.human_decision === 'ACCEPTED' ? 'low' : (r.human_decision === 'EDITED' ? 'medium' : 'high')}">${r.human_decision}</span></td>
          <td style="padding:0.5rem;">${Math.round((r.confidence || 0) * 100)}%</td>
          <td style="padding:0.5rem; color:var(--text-muted);">${r.human_comment || '-'}</td>
        `;
        tbody.appendChild(tr);
      });
    }

    function switchTab(tabId) {
      document.getElementById('diagnostic-tab').style.display = tabId === 'diagnostic-tab' ? 'block' : 'none';
      document.getElementById('metrics-tab').style.display = tabId === 'metrics-tab' ? 'block' : 'none';
      document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
      event.target.classList.add('active');
    }

    window.onload = init;
  </script>
</body>
</html>
"""
