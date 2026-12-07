"""Unified 4-layer verification pipeline (AST, differential, properties, scaling, mutations)."""

from __future__ import annotations

from pathlib import Path

from ..models import VerificationReport
from ..provenance import sha256_text
from ..sandbox.ast_guard import audit_source
from .benchmarks import BenchmarkBundle
from .differential import run_differential_checks
from .mutator import run_mutation_audit
from .properties import run_property_checks
from .scaling import run_scaling_check


def verify_candidate(
    bundle: BenchmarkBundle,
    candidate_code: str,
    *,
    sandbox_root: Path | None = None,
    run_properties: bool = True,
    run_scaling: bool = True,
    run_mutations: bool = False,
    num_property_examples: int = 16,
) -> VerificationReport:
    """Run all active verification layers against candidate_code."""
    ast_res = audit_source(
        candidate_code,
        allowed_imports=bundle.spec.allowed_imports,
        forbidden_calls=bundle.spec.forbidden_calls,
        required_functions=[bundle.spec.required_function],
        check_full_attention_heuristic=bundle.spec.forbid_full_attention_matrix,
    )
    code_hash = sha256_text(candidate_code)
    if not ast_res.passed:
        reasons = sorted({v.code for v in ast_res.violations})
        return VerificationReport(
            slug=bundle.slug,
            verdict="FAIL",
            reason_codes=reasons,
            code_sha256=code_hash,
            ast_audit=ast_res,
        )

    diff_res = run_differential_checks(bundle, candidate_code, sandbox_root=sandbox_root)
    prop_res = (
        run_property_checks(
            bundle,
            candidate_code,
            num_examples=num_property_examples,
            sandbox_root=sandbox_root,
        )
        if run_properties
        else None
    )
    scaling_res = (
        run_scaling_check(bundle, candidate_code, sandbox_root=sandbox_root)
        if run_scaling and bundle.spec.scaling is not None
        else None
    )
    mutation_res = (
        run_mutation_audit(bundle, candidate_code, sandbox_root=sandbox_root)
        if run_mutations and diff_res.passed
        else None
    )

    reason_codes: list[str] = []
    if not diff_res.passed:
        reason_codes.append(diff_res.reason_code or "DIFFERENTIAL_MISMATCH")
    if prop_res is not None and not prop_res.passed:
        code = prop_res.reason_code or "PROPERTY_VIOLATION"
        if code not in reason_codes:
            reason_codes.append(code)
    if scaling_res is not None and not scaling_res.passed:
        code = scaling_res.reason_code or "SCALING_VIOLATION"
        if code not in reason_codes:
            reason_codes.append(code)

    verdict = "PASS" if not reason_codes else "FAIL"
    return VerificationReport(
        slug=bundle.slug,
        verdict=verdict,
        reason_codes=reason_codes,
        code_sha256=code_hash,
        ast_audit=ast_res,
        differential=diff_res,
        properties=prop_res,
        scaling=scaling_res,
        mutations=mutation_res,
    )
