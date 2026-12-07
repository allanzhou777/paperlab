"""HTML, CSS, inline SVG scaling charts, and vanilla JS for the offline PaperForge Workbench."""

from __future__ import annotations

import html
import json
from typing import Any

from ..models import AgentTrajectory, ReproReceipt, VerificationReport

BASE_CSS = """
:root {
  --bg: #0b101b;
  --panel: #121928;
  --panel-2: #182235;
  --border: #26344f;
  --text: #e6edf7;
  --muted: #93a4bf;
  --accent: #38bdf8;
  --green: #22c55e;
  --green-bg: rgba(34, 197, 94, 0.14);
  --red: #f43f5e;
  --red-bg: rgba(244, 63, 94, 0.14);
  --amber: #f59e0b;
  --amber-bg: rgba(245, 158, 11, 0.14);
  --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  line-height: 1.5;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.topbar {
  background: var(--panel);
  border-bottom: 1px solid var(--border);
  padding: 14px 28px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.brand { font-size: 1.15rem; font-weight: 700; letter-spacing: 0.02em; }
.brand span { color: var(--accent); }
.meta-pills { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
.pill {
  font-family: var(--mono);
  font-size: 0.78rem;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--panel-2);
  color: var(--muted);
}
.pill.pass { color: var(--green); background: var(--green-bg); border-color: rgba(34,197,94,0.4); }
.pill.fail { color: var(--red); background: var(--red-bg); border-color: rgba(244,63,94,0.4); }
.pill.warn { color: var(--amber); background: var(--amber-bg); border-color: rgba(245,158,11,0.4); }
.container { max-width: 1240px; margin: 0 auto; padding: 26px 24px 60px; }
h1, h2, h3 { margin: 0 0 12px; font-weight: 600; }
.grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 18px; }
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 18px 20px;
  margin-bottom: 18px;
}
.muted { color: var(--muted); font-size: 0.9rem; }
.code-sig {
  font-family: var(--mono);
  font-size: 0.78rem;
  background: #070b14;
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 8px 10px;
  overflow-x: auto;
  color: #cbd5e1;
  margin: 10px 0;
}
.btn-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
button, .btn {
  cursor: pointer;
  border: 1px solid var(--border);
  background: var(--panel-2);
  color: var(--text);
  padding: 7px 13px;
  border-radius: 6px;
  font-size: 0.85rem;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
button:hover, .btn:hover { border-color: var(--accent); text-decoration: none; }
button.primary { background: #0284c7; border-color: #0ea5e9; color: #fff; }
button.primary:hover { background: #0369a1; }
button.danger { background: rgba(244,63,94,0.18); border-color: var(--red); color: #fda4af; }
button:disabled { opacity: 0.55; cursor: wait; }
table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
th, td {
  text-align: left;
  padding: 9px 10px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
th { color: var(--muted); font-weight: 600; font-size: 0.8rem; text-transform: uppercase; }
.dag {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
  margin: 12px 0;
}
.dag-node {
  background: var(--panel-2);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px 14px;
  min-width: 145px;
}
.dag-node.pass { border-color: rgba(34,197,94,0.55); }
.dag-node.fail { border-color: rgba(244,63,94,0.55); }
.dag-arrow { color: var(--muted); font-weight: 700; }
pre.diff {
  font-family: var(--mono);
  font-size: 0.8rem;
  background: #070b14;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px;
  overflow-x: auto;
  line-height: 1.45;
  margin: 8px 0;
}
.diff-add { color: #4ade80; background: rgba(34,197,94,0.10); display: block; }
.diff-del { color: #fb7185; background: rgba(244,63,94,0.10); display: block; }
.diff-hdr { color: #38bdf8; display: block; }
pre.code {
  font-family: var(--mono);
  font-size: 0.8rem;
  background: #070b14;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px;
  overflow-x: auto;
  max-height: 440px;
}
.probe-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 10px;
  margin-bottom: 12px;
}
label.field { display: flex; flex-direction: column; gap: 4px; font-size: 0.8rem; color: var(--muted); }
input, select {
  background: #070b14;
  border: 1px solid var(--border);
  color: var(--text);
  border-radius: 6px;
  padding: 6px 8px;
  font-family: var(--mono);
  font-size: 0.84rem;
}
.step-card {
  border-left: 3px solid var(--accent);
  padding-left: 14px;
  margin-bottom: 16px;
}
.step-card.fail { border-left-color: var(--red); }
.step-card.pass { border-left-color: var(--green); }
details { margin-top: 8px; }
summary { cursor: pointer; color: var(--accent); font-size: 0.85rem; }
.status-banner {
  padding: 10px 14px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--panel-2);
  margin-top: 10px;
  font-family: var(--mono);
  font-size: 0.84rem;
  display: none;
}
"""


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def render_shell(title: str, body: str, *, provenance_pill: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_esc(title)} — PaperForge Workbench</title>
  <style>{BASE_CSS}</style>
</head>
<body>
  <header class="topbar">
    <div class="brand"><a href="/">Paper<span>Forge</span></a> <span class="muted" style="font-size:0.82rem;font-weight:400">Agent Trace &amp; Verification Workbench</span></div>
    <div class="meta-pills">
      <span class="pill">100% Offline UI</span>
      {provenance_pill}
    </div>
  </header>
  <main class="container">
    {body}
  </main>
</body>
</html>
"""


def render_dashboard(
    benchmarks: list[dict[str, Any]],
    runs: list[dict[str, Any]],
    *,
    git_commit: str,
    git_clean: bool,
    fireworks_available: bool,
) -> str:
    clean_cls = "pass" if git_clean else "warn"
    prov_pill = (
        f'<span class="pill {clean_cls}">git:{_esc(git_commit[:10])} '
        f'({"clean" if git_clean else "dirty"})</span>'
    )

    cards_html: list[str] = []
    for b in benchmarks:
        slug = b["slug"]
        bad_options = "".join(
            f'<option value="{_esc(name)}">{_esc(name)}</option>'
            for name in b.get("bad_implementations", [])
        )
        live_btn = (
            f'<button onclick="triggerRun(\'{_esc(slug)}\', \'live\')">Run Live (Fireworks)</button>'
            if fireworks_available
            else '<button disabled title="Set FIREWORKS_API_KEY to enable">Run Live (No Key)</button>'
        )
        cards_html.append(
            f"""
            <div class="card">
              <div style="display:flex;justify-content:space-between;align-items:start;gap:8px;flex-wrap:wrap">
                <div>
                  <h2 style="margin-bottom:4px">{_esc(slug)} &mdash; {_esc(b["paper_title"])}</h2>
                  <div class="muted" style="font-size:0.84rem">
                    Checks: AST Anti-Cheat + Dense Oracle + Causal Perturbation + Hypothesis Fuzzer + AST Mutator{_esc(" + O(N) RSS Scaling" if b["has_scaling"] else "")}
                  </div>
                </div>
                <span class="pill" title="Number of recorded Fireworks API round-trips in verified_run.jsonl">{_esc(b["cassette_turns"])} recorded LLM turns</span>
              </div>
              <div class="code-sig">{_esc(b["signature_hint"])}</div>
              <div class="btn-row">
                <button class="primary" onclick="triggerRun('{_esc(slug)}', 'replay')">
                  Run Offline Replay
                </button>
                <button onclick="startGated('{_esc(slug)}')">
                  Human-Gated Replay
                </button>
                {live_btn}
              </div>
              <p class="muted" style="font-size:0.8rem;margin:8px 0 12px">
                <strong>Offline Replay</strong> replays the recorded Fireworks cassette while running all sandbox, fuzzer, scaling, and mutation checks live.
                <strong>Human-Gated</strong> pauses after SpecAgent so you approve/reject the contract.
                <strong>Run Live</strong> calls Fireworks models in real time.
              </p>
              <div style="margin-top:8px;display:flex;gap:8px;align-items:center;flex-wrap:wrap">
                <select id="bad-{_esc(slug)}" style="flex:1;min-width:220px">{bad_options}</select>
                <button class="danger" onclick="auditBad('{_esc(slug)}')">Audit Defect (.py)</button>
              </div>
              <p class="muted" style="font-size:0.78rem;margin:6px 0 0">
                Test deliberately broken/cheating <code>bad_implementations/*.py</code> files (e.g. <code>naive_quadratic.py</code>, <code>cheat_import.py</code>, <code>naive_causal_nan.py</code>) to prove the verifier catches them.
              </p>
            </div>
            """
        )

    rows_html: list[str] = []
    for r in runs:
        verdict = r.get("verdict", "FAIL")
        v_cls = "pass" if verdict == "PASS" else "fail"
        link = r.get("href") or f"/runs/{_esc(r['run_id'])}"
        rows_html.append(
            f"""
            <tr>
              <td><a href="{_esc(link)}"><code>{_esc(r["run_id"])}</code></a></td>
              <td><code>{_esc(r["slug"])}</code></td>
              <td><span class="pill">{_esc(r.get("mode", "replay"))}</span></td>
              <td><span class="pill {v_cls}">{_esc(verdict)}</span></td>
              <td>{_esc(r.get("summary", ""))}</td>
              <td class="muted">{_esc(r.get("recorded_at", ""))}</td>
            </tr>
            """
        )

    runs_table = (
        f"""
        <table>
          <thead><tr><th>Run ID</th><th>Benchmark</th><th>Mode</th><th>Verdict</th><th>Evidence Summary</th><th>Timestamp</th></tr></thead>
          <tbody>{''.join(rows_html)}</tbody>
        </table>
        """
        if rows_html
        else '<p class="muted">No runs recorded yet. Click <strong>Run Offline Replay</strong> above.</p>'
    )

    body = f"""
    <div class="card">
      <h1>PaperForge Synthesis &amp; Adversarial Verification</h1>
      <p class="muted">
        Orchestrates <strong>SpecAgent &rarr; Human Gate &rarr; ImplementerAgent (Sandbox Repair) &rarr; Independent RedTeamAgent</strong>.
        Offline replay replays recorded LLM tool calls while executing all generated NumPy code, Hypothesis fuzzers, peak-RSS scaling checks, and AST mutations <strong>live</strong> in the isolated sandbox.
      </p>
      <div id="action-status" class="status-banner"></div>
    </div>

    <div>{''.join(cards_html)}</div>

    <div class="card">
      <h2>Recent Runs &amp; Reference Receipts</h2>
      {runs_table}
    </div>

    <script>
    function showStatus(msg) {{
      const el = document.getElementById("action-status");
      el.style.display = "block";
      el.textContent = msg;
    }}
    async function triggerRun(slug, mode) {{
      showStatus("Running " + mode + " synthesis + live sandbox/oracle/scaling verification for " + slug + "...");
      const resp = await fetch("/api/run", {{
        method: "POST",
        headers: {{"Content-Type": "application/json"}},
        body: JSON.stringify({{slug, mode}})
      }});
      const data = await resp.json();
      if (!resp.ok) {{
        showStatus("Error: " + (data.error || resp.statusText));
        return;
      }}
      window.location.href = data.redirect;
    }}
    async function startGated(slug) {{
      showStatus("Running SpecAgent for " + slug + " and pausing at Human Approval Gate...");
      const resp = await fetch("/api/start-gated", {{
        method: "POST",
        headers: {{"Content-Type": "application/json"}},
        body: JSON.stringify({{slug}})
      }});
      const data = await resp.json();
      if (!resp.ok) {{
        showStatus("Error: " + (data.error || resp.statusText));
        return;
      }}
      window.location.href = data.redirect;
    }}
    async function auditBad(slug) {{
      const sel = document.getElementById("bad-" + slug);
      const filename = sel.value;
      showStatus("Auditing defect " + filename + " against 4-layer verifier...");
      const resp = await fetch("/api/audit-sample", {{
        method: "POST",
        headers: {{"Content-Type": "application/json"}},
        body: JSON.stringify({{slug, filename}})
      }});
      const data = await resp.json();
      if (!resp.ok) {{
        showStatus("Error: " + (data.error || resp.statusText));
        return;
      }}
      window.location.href = data.redirect;
    }}
    </script>
    """
    return render_shell("Dashboard", body, provenance_pill=prov_pill)


def render_human_gate(gate_id: str, slug: str, extracted_spec: dict[str, Any]) -> str:
    eqs = "".join(f"<li><code>{_esc(eq)}</code></li>" for eq in extracted_spec.get("key_equations", []))
    edges = "".join(f"<li>{_esc(e)}</li>" for e in extracted_spec.get("edge_cases", []))
    body = f"""
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <h2>Human-in-the-Loop Contract Approval Gate</h2>
        <span class="pill warn">Awaiting Operator Decision</span>
      </div>
      <p class="muted">
        <strong>SpecAgent</strong> extracted the following mechanism contract for <code>{_esc(slug)}</code>.
        Review the equations, invariants, and edge cases before authorizing <strong>ImplementerAgent</strong> to execute in the sandbox.
      </p>
      <h3>Summary</h3>
      <p>{_esc(extracted_spec.get("summary", ""))}</p>
      <h3>Complexity Claim</h3>
      <p><code>{_esc(extracted_spec.get("complexity_claim", ""))}</code></p>
      <h3>Key Equations</h3>
      <ul>{eqs or '<li class="muted">None listed</li>'}</ul>
      <h3>Edge Cases &amp; Invariants</h3>
      <ul>{edges or '<li class="muted">None listed</li>'}</ul>
      <div class="btn-row">
        <button class="primary" onclick="decide(true)">Approve Contract &amp; Run Implementer + RedTeam</button>
        <button class="danger" onclick="decide(false)">Reject Contract (Abort Run)</button>
      </div>
      <div id="gate-status" class="status-banner"></div>
    </div>
    <script>
    async function decide(approved) {{
      const el = document.getElementById("gate-status");
      el.style.display = "block";
      el.textContent = approved
        ? "Approved! Executing ImplementerAgent, RedTeamAgent, scaling, and AST mutations..."
        : "Rejecting contract and recording HUMAN_REJECTED receipt...";
      const resp = await fetch("/api/gate/{_esc(gate_id)}/decide", {{
        method: "POST",
        headers: {{"Content-Type": "application/json"}},
        body: JSON.stringify({{approved}})
      }});
      const data = await resp.json();
      if (!resp.ok) {{
        el.textContent = "Error: " + (data.error || resp.statusText);
        return;
      }}
      window.location.href = data.redirect;
    }}
    </script>
    """
    return render_shell(f"Human Gate ({slug})", body)


def render_run_inspector(
    trajectory: AgentTrajectory,
    receipt: ReproReceipt,
) -> str:
    v = receipt.verification
    v_cls = "pass" if receipt.verdict == "PASS" else "fail"
    prov_pill = (
        f'<span class="pill {v_cls}">{_esc(receipt.verdict)}</span>'
        f'<span class="pill">commit:{_esc(receipt.provenance.commit[:10])}</span>'
    )

    # 1. DAG timeline
    dag_parts: list[str] = []
    for idx, step in enumerate(trajectory.steps):
        if idx > 0:
            dag_parts.append('<span class="dag-arrow">&rarr;</span>')
        ok = True
        if step.tool_results:
            ok = all(tr.ok for tr in step.tool_results)
        if step.agent_role == "human_gate" and not trajectory.human_approved:
            ok = False
        cls = "pass" if ok else "fail"
        dag_parts.append(
            f'<a href="#step-{step.step_index}" class="dag-node {cls}" style="color:inherit;text-decoration:none">'
            f'<div style="font-size:0.75rem;color:var(--muted)">STEP {step.step_index}</div>'
            f'<strong>{_esc(step.agent_role)}</strong>'
            f'<div style="font-size:0.75rem;color:var(--muted)">{_esc(step.model.split("/")[-1])}</div>'
            f"</a>"
        )

    # 2. Scaling SVG chart (if present)
    scaling_html = ""
    if v.scaling is not None:
        scaling_html = f"""
        <div class="card">
          <h2>Empirical Peak-RSS Memory Scaling (Fresh Subprocess per N)</h2>
          <p class="muted">{_esc(v.scaling.detail)}</p>
          {render_scaling_svg(v.scaling.model_dump())}
        </div>
        """

    # 3. Repair diffs & final candidate
    diffs_html: list[str] = []
    for step in trajectory.steps:
        if step.diff_from_previous:
            diffs_html.append(
                f"<h4>Step {step.step_index} ({_esc(step.agent_role)}) Unified Diff</h4>"
                f"{_render_colored_diff(step.diff_from_previous)}"
            )

    # 4. Differential & Property summary
    diff_rows = ""
    if v.differential:
        diff_rows = "".join(
            f"<tr><td><code>{_esc(c.case_id)}</code></td>"
            f"<td><span class='pill {'pass' if c.passed else 'fail'}'>{'PASS' if c.passed else 'FAIL'}</span></td>"
            f"<td><code>{_esc(f'{c.max_abs_err:.2e}' if c.max_abs_err is not None else 'n/a')}</code></td>"
            f"<td>{_esc(c.detail)}</td></tr>"
            for c in v.differential.cases
        )

    # 5. AST Mutation Matrix
    mut_html = ""
    if v.mutations:
        m_rows = "".join(
            f"<tr><td><code>{_esc(m.mutant_id)}</code></td>"
            f"<td>{_esc(m.operator)} (L{_esc(m.line)})</td>"
            f"<td>{_esc(m.description)}</td>"
            f"<td><span class='pill {'pass' if m.killed else 'fail'}'>{'KILLED' if m.killed else 'SURVIVED'}</span></td>"
            f"<td><code>{_esc(m.reason_code or 'NONE')}</code></td></tr>"
            for m in v.mutations.mutants
        )
        mut_html = f"""
        <div class="card">
          <h2>Automated AST Mutation Kill Matrix ({v.mutations.killed}/{v.mutations.total} = {v.mutations.kill_rate * 100:.1f}%)</h2>
          <table>
            <thead><tr><th>ID</th><th>Operator</th><th>Mutation</th><th>Status</th><th>Discriminator</th></tr></thead>
            <tbody>{m_rows}</tbody>
          </table>
        </div>
        """

    # 6. Steps detail
    step_cards: list[str] = []
    for step in trajectory.steps:
        ok = all(tr.ok for tr in step.tool_results) if step.tool_results else True
        s_cls = "pass" if ok else "fail"
        tool_blocks = ""
        for tc in step.tool_calls:
            args_preview = {k: (v_val[:240] + "..." if isinstance(v_val, str) and len(v_val) > 240 else v_val) for k, v_val in tc.arguments.items()}
            tool_blocks += (
                f"<details><summary>Tool Call: <code>{_esc(tc.name)}</code></summary>"
                f"<pre class='code'>{_esc(json.dumps(args_preview, indent=2))}</pre></details>"
            )
        for tr in step.tool_results:
            tool_blocks += (
                f"<details {'open' if not tr.ok else ''}><summary>Tool Result: <code>{_esc(tr.name)}</code> "
                f"({'OK' if tr.ok else 'FAIL'})</summary>"
                f"<pre class='code'>{_esc(json.dumps(tr.output, indent=2))}</pre></details>"
            )
        step_cards.append(
            f"""
            <div id="step-{step.step_index}" class="step-card {s_cls}">
              <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap">
                <strong>Step {step.step_index}: {_esc(step.agent_role)}</strong>
                <span class="muted">model={_esc(step.model)} | {step.latency_ms:.0f} ms | tokens={step.prompt_tokens}+{step.completion_tokens}</span>
              </div>
              {f'<p class="muted" style="margin:4px 0">{_esc(step.assistant_content)}</p>' if step.assistant_content else ''}
              {tool_blocks}
            </div>
            """
        )

    probe_form = _render_probe_form(receipt.slug, receipt.run_id)

    body = f"""
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
        <div>
          <h1>Run <code>{_esc(receipt.run_id)}</code> &mdash; <code>{_esc(receipt.slug)}</code></h1>
          <div class="muted">Claim: <code>{_esc(receipt.claim_id)}</code> | Mode: <code>{_esc(receipt.mode)}</code> | Terminated: <code>{_esc(trajectory.terminated_reason)}</code></div>
        </div>
        <span class="pill {v_cls}" style="font-size:1rem;padding:6px 14px">{_esc(receipt.verdict)}</span>
      </div>
      <div class="dag">{''.join(dag_parts)}</div>
      <div class="muted" style="font-size:0.82rem">
        Tokens: {trajectory.total_prompt_tokens} prompt + {trajectory.total_completion_tokens} completion |
        Wall time: {trajectory.wall_seconds}s |
        Candidate SHA-256: <code>{_esc(v.code_sha256[:16])}</code>
      </div>
    </div>

    {scaling_html}

    <div class="card">
      <h2>Live Custom Adversarial Probe (Sandboxed vs. Independent Oracle)</h2>
      <p class="muted">Test arbitrary corner-case parameters on this candidate implementation live inside the isolated sandbox.</p>
      {probe_form}
      <div id="probe-result" class="status-banner"></div>
    </div>

    <div class="card">
      <h2>Differential &amp; Property Oracles</h2>
      <p class="muted">
        Differential: {_esc(v.differential.summary if v.differential else 'n/a')} |
        Hypothesis Fuzzing: {_esc(v.properties.detail if v.properties else 'n/a')}
      </p>
      <table>
        <thead><tr><th>Case ID</th><th>Status</th><th>Max Abs Err</th><th>Detail</th></tr></thead>
        <tbody>{diff_rows}</tbody>
      </table>
    </div>

    {mut_html}

    <div class="card">
      <h2>Repair Diffs &amp; Final Synthesized Implementation</h2>
      {''.join(diffs_html) or '<p class="muted">No repair diffs.</p>'}
      <details open>
        <summary>Final Candidate Source (<code>candidate.py</code>)</summary>
        <pre class="code">{_esc(trajectory.final_code)}</pre>
      </details>
    </div>

    <div class="card">
      <h2>Full Agent Execution Trace</h2>
      {''.join(step_cards)}
    </div>
    """
    return render_shell(f"Run {receipt.run_id}", body, provenance_pill=prov_pill)


def render_audit_report(slug: str, filename: str, source: str, report: VerificationReport) -> str:
    v_cls = "pass" if report.verdict == "PASS" else "fail"
    scaling_html = ""
    if report.scaling is not None:
        scaling_html = f"""
        <div class="card">
          <h2>Empirical Peak-RSS Memory Scaling</h2>
          <p class="muted">{_esc(report.scaling.detail)}</p>
          {render_scaling_svg(report.scaling.model_dump())}
        </div>
        """
    ast_items = "".join(
        f"<li><code>{_esc(viol.code)}</code> (line {_esc(viol.line)}): {_esc(viol.message)}</li>"
        for viol in report.ast_audit.violations
    )
    body = f"""
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <h1>Defect Audit: <code>{_esc(slug)}</code> / <code>{_esc(filename)}</code></h1>
        <span class="pill {v_cls}" style="font-size:1rem">{_esc(report.verdict)}</span>
      </div>
      <p>Reason codes: <code>{_esc(', '.join(report.reason_codes) or 'NONE')}</code></p>
      {f'<ul>{ast_items}</ul>' if ast_items else ''}
      <p class="muted">
        Differential: {_esc(report.differential.summary if report.differential else 'not executed (blocked by AST guard)')}<br/>
        Properties: {_esc(report.properties.detail if report.properties else 'not executed')}
      </p>
    </div>
    {scaling_html}
    <div class="card">
      <h2>Audited Source</h2>
      <pre class="code">{_esc(source)}</pre>
    </div>
    """
    return render_shell(f"Audit {filename}", body)


def render_scaling_svg(scaling: dict[str, Any]) -> str:
    """Render an inline SVG chart comparing Naive O(N^2) vs Candidate Peak RSS (MB)."""
    cand = scaling.get("measurements") or []
    naive = scaling.get("naive_measurements") or []
    if not cand:
        return '<p class="muted">No scaling measurements available.</p>'

    width, height = 680, 260
    pad_l, pad_r, pad_t, pad_b = 64, 24, 24, 42
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    all_pts = cand + naive
    min_n = min(p["n"] for p in all_pts)
    max_n = max(p["n"] for p in all_pts)
    max_mb = max([p["delta_mb"] for p in all_pts] + [40.0]) * 1.1

    def sx(n_val: float) -> float:
        if max_n == min_n:
            return pad_l + plot_w / 2.0
        return pad_l + ((n_val - min_n) / (max_n - min_n)) * plot_w

    def sy(mb_val: float) -> float:
        return pad_t + plot_h - (mb_val / max_mb) * plot_h

    cand_pts = " ".join(f"{sx(p['n']):.1f},{sy(p['delta_mb']):.1f}" for p in cand)
    naive_pts = " ".join(f"{sx(p['n']):.1f},{sy(p['delta_mb']):.1f}" for p in naive)

    cand_dots = "".join(
        f'<circle cx="{sx(p["n"]):.1f}" cy="{sy(p["delta_mb"]):.1f}" r="4.5" fill="#22c55e" />'
        f'<text x="{sx(p["n"]):.1f}" y="{sy(p["delta_mb"]) - 9:.1f}" text-anchor="middle" '
        f'fill="#4ade80" font-size="11" font-family="monospace">{p["delta_mb"]:.1f}M</text>'
        for p in cand
    )
    naive_dots = "".join(
        f'<circle cx="{sx(p["n"]):.1f}" cy="{sy(p["delta_mb"]):.1f}" r="4.5" fill="#f43f5e" />'
        f'<text x="{sx(p["n"]):.1f}" y="{sy(p["delta_mb"]) - 9:.1f}" text-anchor="middle" '
        f'fill="#fda4af" font-size="11" font-family="monospace">{p["delta_mb"]:.1f}M</text>'
        for p in naive
    )
    x_ticks = "".join(
        f'<text x="{sx(p["n"]):.1f}" y="{height - 14}" text-anchor="middle" '
        f'fill="#93a4bf" font-size="11" font-family="monospace">N={p["n"]}</text>'
        for p in cand
    )
    limit_mb = float(scaling.get("max_allowed_delta_mb") or 35.0)
    limit_y = sy(limit_mb)

    return f"""
    <svg viewBox="0 0 {width} {height}" style="width:100%;max-width:720px;background:#070b14;border:1px solid #26344f;border-radius:8px">
      <line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="#334155" />
      <line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{width - pad_r}" y2="{pad_t + plot_h}" stroke="#334155" />
      <line x1="{pad_l}" y1="{limit_y:.1f}" x2="{width - pad_r}" y2="{limit_y:.1f}" stroke="#f59e0b" stroke-dasharray="4 4" />
      <text x="{width - pad_r - 4}" y="{limit_y - 5:.1f}" text-anchor="end" fill="#f59e0b" font-size="10" font-family="monospace">O(N) cap ({limit_mb:.0f} MB)</text>
      {f'<polyline fill="none" stroke="#f43f5e" stroke-width="2.5" points="{naive_pts}" />' if naive_pts else ''}
      <polyline fill="none" stroke="#22c55e" stroke-width="2.5" points="{cand_pts}" />
      {naive_dots}
      {cand_dots}
      {x_ticks}
      <text x="16" y="{pad_t + 10}" fill="#93a4bf" font-size="11" font-family="monospace">MB</text>
      <text x="{pad_l + 10}" y="{pad_t + 14}" fill="#4ade80" font-size="11" font-family="monospace">Candidate (exp={_esc(scaling.get("candidate_exponent"))})</text>
      {f'<text x="{pad_l + 10}" y="{pad_t + 30}" fill="#fda4af" font-size="11" font-family="monospace">Naive O(N^2) (exp={_esc(scaling.get("naive_exponent"))})</text>' if naive else ''}
    </svg>
    """


def _render_colored_diff(diff_text: str) -> str:
    spans: list[str] = []
    for line in diff_text.splitlines():
        esc = _esc(line)
        if line.startswith("+++") or line.startswith("---") or line.startswith("@@"):
            spans.append(f'<span class="diff-hdr">{esc}</span>')
        elif line.startswith("+"):
            spans.append(f'<span class="diff-add">{esc}</span>')
        elif line.startswith("-"):
            spans.append(f'<span class="diff-del">{esc}</span>')
        else:
            spans.append(f"<span>{esc}</span>\n")
    return f'<pre class="diff">{"".join(spans)}</pre>'


def _render_probe_form(slug: str, run_id: str) -> str:
    if slug == "flash-attention":
        fields = """
        <label class="field">N (seq len)<input id="p-n" type="number" value="19" min="1" max="64" /></label>
        <label class="field">d (head dim)<input id="p-d" type="number" value="5" min="1" max="32" /></label>
        <label class="field">dv (value dim)<input id="p-dv" type="number" value="7" min="1" max="32" /></label>
        <label class="field">block_size<input id="p-bs" type="number" value="4" min="1" max="64" /></label>
        <label class="field">logit_scale<input id="p-ls" type="number" value="50" step="1" min="0.1" max="500" /></label>
        <label class="field">causal<select id="p-causal"><option value="true" selected>true</option><option value="false">false</option></select></label>
        """
        js_payload = """
        const params = {
          n: Number(document.getElementById("p-n").value),
          d: Number(document.getElementById("p-d").value),
          dv: Number(document.getElementById("p-dv").value),
          block_size: Number(document.getElementById("p-bs").value),
          logit_scale: Number(document.getElementById("p-ls").value),
          causal: document.getElementById("p-causal").value === "true",
          seed: Math.floor(Math.random() * 10000)
        };
        """
    elif slug == "rope":
        fields = """
        <label class="field">N (seq len)<input id="p-n" type="number" value="15" min="1" max="64" /></label>
        <label class="field">d (even)<input id="p-d" type="number" value="12" min="2" max="32" step="2" /></label>
        <label class="field">base<input id="p-base" type="number" value="500000" /></label>
        <label class="field">max_pos<input id="p-mp" type="number" value="4096" min="1" /></label>
        """
        js_payload = """
        const params = {
          n: Number(document.getElementById("p-n").value),
          d: Number(document.getElementById("p-d").value),
          base: Number(document.getElementById("p-base").value),
          max_pos: Number(document.getElementById("p-mp").value),
          seed: Math.floor(Math.random() * 10000)
        };
        """
    else:
        fields = """
        <label class="field">N<input id="p-n" type="number" value="8" min="1" max="32" /></label>
        <label class="field">d_in<input id="p-in" type="number" value="10" min="2" max="16" /></label>
        <label class="field">d_out<input id="p-out" type="number" value="6" min="2" max="16" /></label>
        <label class="field">rank r<input id="p-r" type="number" value="3" min="1" max="8" /></label>
        <label class="field">alpha<input id="p-alpha" type="number" value="16" /></label>
        """
        js_payload = """
        const params = {
          n: Number(document.getElementById("p-n").value),
          d_in: Number(document.getElementById("p-in").value),
          d_out: Number(document.getElementById("p-out").value),
          r: Number(document.getElementById("p-r").value),
          alpha: Number(document.getElementById("p-alpha").value),
          seed: Math.floor(Math.random() * 10000)
        };
        """

    return f"""
    <div class="probe-grid">{fields}</div>
    <button class="primary" onclick="runProbe()">Run Live Probe in Sandbox</button>
    <script>
    async function runProbe() {{
      const outEl = document.getElementById("probe-result");
      outEl.style.display = "block";
      outEl.textContent = "Executing probe inside isolated sandbox vs. independent oracle...";
      {js_payload}
      const resp = await fetch("/api/probe", {{
        method: "POST",
        headers: {{"Content-Type": "application/json"}},
        body: JSON.stringify({{run_id: "{_esc(run_id)}", params}})
      }});
      const data = await resp.json();
      outEl.textContent = JSON.stringify(data, null, 2);
    }}
    </script>
    """
