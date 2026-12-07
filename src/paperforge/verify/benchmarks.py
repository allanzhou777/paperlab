"""Benchmark loader for PaperForge paper mechanism contracts and independent oracles."""

from __future__ import annotations

import importlib.util
import tomllib
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

from ..errors import PaperForgeError
from ..models import MechanismSpec


@dataclass(frozen=True)
class BenchmarkBundle:
    """Loaded benchmark directory containing spec, paper excerpt, and isolated oracle module."""

    slug: str
    directory: Path
    spec: MechanismSpec
    paper_excerpt: str
    oracle_module: ModuleType


def benchmarks_root(project_root: Path) -> Path:
    return project_root / "benchmarks"


def discover_benchmarks(project_root: Path) -> list[str]:
    root = benchmarks_root(project_root)
    if not root.is_dir():
        return []
    return sorted(
        entry.name
        for entry in root.iterdir()
        if entry.is_dir() and (entry / "spec.toml").is_file() and (entry / "oracle.py").is_file()
    )


def load_benchmark(project_root: Path, slug: str) -> BenchmarkBundle:
    resolved_root = benchmarks_root(project_root).resolve()
    bench_dir = (resolved_root / slug).resolve()
    if not bench_dir.is_relative_to(resolved_root) or not bench_dir.is_dir():
        raise PaperForgeError("BENCHMARK_NOT_FOUND", f"Unknown benchmark '{slug}'.")

    spec_path = bench_dir / "spec.toml"
    excerpt_path = bench_dir / "paper_excerpt.md"
    oracle_path = bench_dir / "oracle.py"
    if not (spec_path.is_file() and excerpt_path.is_file() and oracle_path.is_file()):
        raise PaperForgeError(
            "BENCHMARK_INVALID",
            f"Benchmark '{slug}' is missing spec.toml, paper_excerpt.md, or oracle.py.",
        )

    raw_spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    spec = MechanismSpec.model_validate(raw_spec)
    excerpt = excerpt_path.read_text(encoding="utf-8")
    oracle_module = _load_oracle_module(slug, oracle_path)

    return BenchmarkBundle(
        slug=slug,
        directory=bench_dir,
        spec=spec,
        paper_excerpt=excerpt,
        oracle_module=oracle_module,
    )


def _load_oracle_module(slug: str, oracle_path: Path) -> ModuleType:
    module_name = f"paperforge_oracle_{slug.replace('-', '_')}"
    spec = importlib.util.spec_from_file_location(module_name, oracle_path)
    if spec is None or spec.loader is None:
        raise PaperForgeError("BENCHMARK_INVALID", f"Unable to load oracle at {oracle_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
