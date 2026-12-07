"""Unit/integration tests for the offline PaperForge Agent Trace & Diff Workbench HTTP UI."""

from __future__ import annotations

import threading
from pathlib import Path

import httpx

from paperforge.ui.server import create_server

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_workbench_dashboard_replay_svg_probe_and_human_gate() -> None:
    server = create_server(PROJECT_ROOT, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"

    try:
        with httpx.Client(base_url=base, timeout=30.0) as client:
            home = client.get("/")
            assert home.status_code == 200
            assert "flash-attention" in home.text

            r_fa = client.post("/api/run", json={"slug": "flash-attention", "mode": "replay"})
            assert r_fa.status_code == 200
            redirect = r_fa.json()["redirect"]
            run_id = redirect.removeprefix("/runs/")

            page = client.get(redirect)
            assert page.status_code == 200
            assert "<svg" in page.text
            assert "Automated AST Mutation Kill Matrix" in page.text
            assert "Unified Diff" in page.text

            probe = client.post(
                "/api/probe",
                json={
                    "run_id": run_id,
                    "params": {
                        "n": 19,
                        "d": 5,
                        "dv": 7,
                        "block_size": 4,
                        "causal": True,
                        "logit_scale": 50.0,
                        "seed": 42,
                    },
                },
            )
            assert probe.status_code == 200
            pdata = probe.json()
            assert pdata["probe"]["passed"] is True

            gated = client.post("/api/start-gated", json={"slug": "flash-attention"})
            assert gated.status_code == 200
            gate_path = gated.json()["redirect"]
            gate_page = client.get(gate_path)
            assert gate_page.status_code == 200
            assert "Human-in-the-Loop Contract Approval Gate" in gate_page.text

            gate_id = gate_path.removeprefix("/gate/")
            dec = client.post(f"/api/gate/{gate_id}/decide", json={"approved": False})
            assert dec.status_code == 200
            rej_page = client.get(dec.json()["redirect"])
            assert rej_page.status_code == 200
            assert "HUMAN_REJECTED" in rej_page.text

            bad = client.post(
                "/api/audit-sample",
                json={"slug": "flash-attention", "filename": "naive_quadratic.py"},
            )
            assert bad.status_code == 200
            bad_page = client.get(bad.json()["redirect"])
            assert bad_page.status_code == 200
            assert "SCALING_VIOLATION" in bad_page.text
            assert "<svg" in bad_page.text
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)
