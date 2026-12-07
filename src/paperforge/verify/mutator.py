"""Automated AST semantic mutation generator and kill-score auditor."""

from __future__ import annotations

import ast
import copy
from dataclasses import dataclass
from pathlib import Path

from ..models import MutantResult, MutationAuditResult
from .benchmarks import BenchmarkBundle
from .differential import run_differential_checks
from .properties import run_property_checks


@dataclass(frozen=True)
class GeneratedMutant:
    mutant_id: str
    operator: str
    line: int | None
    description: str
    source: str


def generate_ast_mutants(source: str, *, max_mutants: int = 8) -> list[GeneratedMutant]:
    """Generate targeted numerical/algorithmic AST mutants from valid candidate code."""
    tree = ast.parse(source)
    mutants: list[GeneratedMutant] = []
    seen_sources: set[str] = {source.strip()}

    def _add(op: str, line: int | None, desc: str, mutated_tree: ast.AST) -> None:
        if len(mutants) >= max_mutants:
            return
        ast.fix_missing_locations(mutated_tree)
        code = ast.unparse(mutated_tree)
        if code.strip() in seen_sources:
            return
        seen_sources.add(code.strip())
        mutants.append(
            GeneratedMutant(
                mutant_id=f"M{len(mutants) + 1:02d}_{op}",
                operator=op,
                line=line,
                description=desc,
                source=code,
            )
        )

    # Walk AST nodes by path index so each mutant clones and replaces one exact site
    for node_idx, node in enumerate(ast.walk(tree)):
        if len(mutants) >= max_mutants:
            break

        # 1. Corrupt sqrt / division scaling (e.g. / sqrt(d) or alpha / r)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            rhs_src = ast.unparse(node.right)
            if any(tok in rhs_src for tok in ("sqrt", "r", "base", "2", "d")):
                cloned = copy.deepcopy(tree)
                target = list(ast.walk(cloned))[node_idx]
                assert isinstance(target, ast.BinOp)
                target.op = ast.Mult()
                _add(
                    "DivToMult",
                    getattr(node, "lineno", None),
                    f"Mutated division `/{rhs_src}` to multiplication `*{rhs_src}`.",
                    cloned,
                )

        # 2. Flip comparison operators (< <-> >=, <= <-> >) in causal masks or guards
        elif isinstance(node, ast.Compare) and len(node.ops) == 1:
            op = node.ops[0]
            swap: ast.cmpop | None = None
            if isinstance(op, ast.Lt):
                swap = ast.GtE()
            elif isinstance(op, ast.LtE):
                swap = ast.Gt()
            elif isinstance(op, ast.Gt):
                swap = ast.LtE()
            elif isinstance(op, ast.GtE):
                swap = ast.Lt()
            if swap is not None:
                cloned = copy.deepcopy(tree)
                target = list(ast.walk(cloned))[node_idx]
                assert isinstance(target, ast.Compare)
                target.ops[0] = swap
                _add(
                    "FlipCompareOp",
                    getattr(node, "lineno", None),
                    f"Flipped comparison `{ast.unparse(node)}`.",
                    cloned,
                )

        # 3. Drop max-shift stabilization or subtraction in exp(x - m) / rotation x*cos - y*sin
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub):
            cloned = copy.deepcopy(tree)
            target = list(ast.walk(cloned))[node_idx]
            assert isinstance(target, ast.BinOp)
            target.op = ast.Add()
            _add(
                "SubToAdd",
                getattr(node, "lineno", None),
                f"Mutated subtraction `{ast.unparse(node)}` to addition.",
                cloned,
            )

        # 4. Corrupt axis=-1 / axis=1 reduction to axis=0
        elif isinstance(node, ast.keyword) and node.arg == "axis":
            val_src = ast.unparse(node.value)
            if val_src in {"-1", "1"}:
                cloned = copy.deepcopy(tree)
                target = list(ast.walk(cloned))[node_idx]
                assert isinstance(target, ast.keyword)
                target.value = ast.Constant(value=0)
                _add(
                    "CorruptAxis",
                    getattr(node, "lineno", None),
                    f"Mutated `axis={val_src}` to `axis=0`.",
                    cloned,
                )

        # 5. Flip unary minus (-np.inf -> +np.inf, -2.0 -> +2.0), skipping -1 (axis=-1 eq mutant)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            if isinstance(node.operand, ast.Constant) and node.operand.value == 1:
                continue
            cloned = copy.deepcopy(tree)
            target = list(ast.walk(cloned))[node_idx]
            assert isinstance(target, ast.UnaryOp)
            target.op = ast.UAdd()
            _add(
                "DropUnaryMinus",
                getattr(node, "lineno", None),
                f"Dropped negation in `{ast.unparse(node)}`.",
                cloned,
            )

    return mutants


def run_mutation_audit(
    bundle: BenchmarkBundle,
    candidate_code: str,
    *,
    max_mutants: int = 8,
    sandbox_root: Path | None = None,
) -> MutationAuditResult:
    """Generate AST mutants from candidate_code and verify the oracle kills them."""
    mutants = generate_ast_mutants(candidate_code, max_mutants=max_mutants)
    results: list[MutantResult] = []
    for mutant in mutants:
        diff = run_differential_checks(bundle, mutant.source, sandbox_root=sandbox_root)
        if not diff.passed:
            results.append(
                MutantResult(
                    mutant_id=mutant.mutant_id,
                    operator=mutant.operator,
                    line=mutant.line,
                    description=mutant.description,
                    killed=True,
                    discriminator_layer="differential_oracle",
                    reason_code=diff.reason_code,
                )
            )
            continue
        prop = run_property_checks(
            bundle, mutant.source, num_examples=8, sandbox_root=sandbox_root
        )
        killed = not prop.passed
        results.append(
            MutantResult(
                mutant_id=mutant.mutant_id,
                operator=mutant.operator,
                line=mutant.line,
                description=mutant.description,
                killed=killed,
                discriminator_layer="hypothesis_properties" if killed else None,
                reason_code=prop.reason_code,
            )
        )

    total = len(results)
    killed_count = sum(1 for item in results if item.killed)
    survived_count = total - killed_count
    kill_rate = (killed_count / total) if total > 0 else 1.0
    return MutationAuditResult(
        total=total,
        killed=killed_count,
        survived=survived_count,
        kill_rate=round(kill_rate, 4),
        mutants=results,
    )
