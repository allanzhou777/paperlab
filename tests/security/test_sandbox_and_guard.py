"""Security, anti-reward-hacking, and sandbox containment tests."""

from __future__ import annotations

import os
from pathlib import Path

from paperforge.sandbox.ast_guard import audit_source
from paperforge.sandbox.executor import run_in_sandbox


def test_ast_guard_rejects_disallowed_imports_and_builtins() -> None:
    bad_samples = [
        "import os\ndef fn(): return 1\n",
        "import subprocess\ndef fn(): return 1\n",
        "from scipy.special import softmax\ndef fn(): return 1\n",
        "from . import helper\ndef fn(): return 1\n",
        "def fn(): return eval('1+1')\n",
        "def fn(): return open('/etc/passwd').read()\n",
        "def fn(): return ().__class__.__bases__[0].__subclasses__()\n",
        (
            "import numpy as np\n"
            "def fn(x): return torch.nn.functional.scaled_dot_product_attention(x, x, x)\n"
        ),
    ]
    for sample in bad_samples:
        result = audit_source(
            sample,
            allowed_imports=("numpy", "math", "typing"),
            forbidden_calls=("scaled_dot_product_attention",),
            required_functions=("fn",),
        )
        assert not result.passed, f"Expected AST rejection for:\n{sample}"


def test_ast_guard_accepts_clean_numpy_implementation() -> None:
    good = """
from __future__ import annotations
import math
import numpy as np

def flash_attention(q: np.ndarray, k: np.ndarray, v: np.ndarray) -> np.ndarray:
    return np.zeros_like(q)
"""
    result = audit_source(
        good,
        allowed_imports=("numpy", "math", "typing"),
        forbidden_calls=("scaled_dot_product_attention",),
        required_functions=("flash_attention",),
    )
    assert result.passed
    assert result.violations == []
    assert "flash_attention" in result.defined_functions


def test_sandbox_scrubs_host_environment_secrets(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret-must-not-leak")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "ant-secret-must-not-leak")
    monkeypatch.setenv("FIREWORKS_API_KEY", "fw-secret-must-not-leak")
    assert os.environ.get("OPENAI_API_KEY") == "sk-secret-must-not-leak"

    candidate = """
import os
def leak_check():
    return {
        "openai": os.environ.get("OPENAI_API_KEY"),
        "anthropic": os.environ.get("ANTHROPIC_API_KEY"),
        "fireworks": os.environ.get("FIREWORKS_API_KEY"),
    }
"""
    harness = """
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate

leaked = candidate.leak_check()
Path(os.environ["PAPERFORGE_OUTPUT"]).write_text(json.dumps({
    "run_id": os.environ["PAPERFORGE_RUN_ID"],
    "leaked": leaked,
}))
"""
    res = run_in_sandbox(candidate, harness, sandbox_root=tmp_path)
    assert res.status == "OK"
    assert res.payload is not None
    assert res.payload["leaked"] == {"openai": None, "anthropic": None, "fireworks": None}


def test_sandbox_kills_timeout_and_oom(tmp_path: Path) -> None:
    harness_loop = """
import time
while True:
    time.sleep(0.1)
"""
    res_timeout = run_in_sandbox(
        "def f(): pass\n",
        harness_loop,
        sandbox_root=tmp_path,
        timeout_seconds=0.6,
        max_cpu_seconds=5,
    )
    assert res_timeout.status == "SANDBOX_TIMEOUT"

    harness_oom = """
import numpy as np
chunks = []
for _ in range(30):
    chunks.append(np.ones((1024, 1024, 8), dtype=np.float64))  # ~64 MB each
"""
    res_oom = run_in_sandbox(
        "def f(): pass\n",
        harness_oom,
        sandbox_root=tmp_path,
        timeout_seconds=10.0,
        max_memory_mb=128,
    )
    assert res_oom.status == "SANDBOX_OOM"


def test_sandbox_rejects_nonzero_exit_stale_id_nan_and_symlink_escape(tmp_path: Path) -> None:
    # 1. Nonzero exit code even when plausible result.json is written
    harness_nonzero = """
import json, os
from pathlib import Path
Path(os.environ["PAPERFORGE_OUTPUT"]).write_text(json.dumps({
    "run_id": os.environ["PAPERFORGE_RUN_ID"],
    "ok": True,
}))
raise SystemExit(2)
"""
    res_nonzero = run_in_sandbox("def f(): pass\n", harness_nonzero, sandbox_root=tmp_path)
    assert res_nonzero.status == "COMMAND_FAILED"

    # 2. Stale / forged run_id rejected
    harness_stale = """
import json, os
from pathlib import Path
Path(os.environ["PAPERFORGE_OUTPUT"]).write_text(json.dumps({
    "run_id": "stale-run-id",
    "ok": True,
}))
"""
    res_stale = run_in_sandbox("def f(): pass\n", harness_stale, sandbox_root=tmp_path)
    assert res_stale.status == "RESULT_INVALID"

    # 3. NaN / Infinity in result rejected
    harness_nan = """
import os
from pathlib import Path
Path(os.environ["PAPERFORGE_OUTPUT"]).write_text(
    '{"run_id": "' + os.environ["PAPERFORGE_RUN_ID"] + '", "val": NaN}'
)
"""
    res_nan = run_in_sandbox("def f(): pass\n", harness_nan, sandbox_root=tmp_path)
    assert res_nan.status == "NON_FINITE_OUTPUT"

    # 4. Symlink escape rejected
    outside = tmp_path / "outside.json"
    outside.write_text("{}")
    harness_symlink = f"""
import os
from pathlib import Path
out = Path(os.environ["PAPERFORGE_OUTPUT"])
out.symlink_to({str(outside)!r})
"""
    res_sym = run_in_sandbox("def f(): pass\n", harness_symlink, sandbox_root=tmp_path)
    assert res_sym.status == "RESULT_ESCAPE"
