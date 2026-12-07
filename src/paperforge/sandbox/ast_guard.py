"""Static AST security and anti-reward-hacking guard."""

from __future__ import annotations

import ast
from collections.abc import Iterable

from ..models import AstAuditResult, AstViolation

DANGEROUS_BUILTINS = frozenset(
    {
        "__import__",
        "breakpoint",
        "compile",
        "delattr",
        "dir",
        "eval",
        "exec",
        "getattr",
        "globals",
        "input",
        "locals",
        "memoryview",
        "open",
        "setattr",
        "vars",
    }
)

DANGEROUS_DUNDERS = frozenset(
    {
        "__bases__",
        "__builtins__",
        "__class__",
        "__code__",
        "__dict__",
        "__getattribute__",
        "__globals__",
        "__import__",
        "__mro__",
        "__reduce__",
        "__reduce_ex__",
        "__subclasses__",
    }
)

MAX_SOURCE_BYTES = 100_000


def audit_source(
    source: str,
    *,
    allowed_imports: Iterable[str] = ("numpy", "math", "typing", "__future__"),
    forbidden_calls: Iterable[str] = (),
    required_functions: Iterable[str] = (),
    check_full_attention_heuristic: bool = False,
) -> AstAuditResult:
    """Inspect untrusted Python source via AST before any sandbox execution."""
    allowed_set = set(allowed_imports) | {"__future__"}
    forbidden_set = set(forbidden_calls)
    required_set = set(required_functions)
    violations: list[AstViolation] = []
    warnings: list[str] = []
    imports: list[str] = []
    defined_functions: list[str] = []

    if len(source.encode("utf-8", errors="replace")) > MAX_SOURCE_BYTES:
        violations.append(
            AstViolation(
                code="AST_SIZE_LIMIT",
                message=f"Source exceeds {MAX_SOURCE_BYTES} bytes.",
            )
        )
        return AstAuditResult(passed=False, violations=violations)

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        violations.append(
            AstViolation(
                code="AST_SYNTAX_ERROR",
                message=f"SyntaxError: {exc.msg}",
                line=exc.lineno,
                col=exc.offset,
            )
        )
        return AstAuditResult(passed=False, violations=violations)

    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            defined_functions.append(node.name)
        elif isinstance(node, ast.AsyncFunctionDef):
            violations.append(
                AstViolation(
                    code="AST_POLICY_VIOLATION",
                    message=f"Async function '{node.name}' is not allowed.",
                    line=node.lineno,
                    col=node.col_offset,
                )
            )

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top_module = alias.name.split(".", 1)[0]
                imports.append(alias.name)
                if top_module not in allowed_set:
                    violations.append(
                        AstViolation(
                            code="AST_POLICY_VIOLATION",
                            message=f"Disallowed import '{alias.name}'.",
                            line=node.lineno,
                            col=node.col_offset,
                        )
                    )
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0 or node.module is None:
                violations.append(
                    AstViolation(
                        code="AST_POLICY_VIOLATION",
                        message="Relative imports are not allowed.",
                        line=node.lineno,
                        col=node.col_offset,
                    )
                )
            else:
                top_module = node.module.split(".", 1)[0]
                imports.append(node.module)
                if top_module not in allowed_set:
                    violations.append(
                        AstViolation(
                            code="AST_POLICY_VIOLATION",
                            message=f"Disallowed import from '{node.module}'.",
                            line=node.lineno,
                            col=node.col_offset,
                        )
                    )
        elif isinstance(node, ast.Name):
            if node.id in DANGEROUS_BUILTINS:
                violations.append(
                    AstViolation(
                        code="AST_POLICY_VIOLATION",
                        message=f"Forbidden builtin or identifier '{node.id}'.",
                        line=node.lineno,
                        col=node.col_offset,
                    )
                )
            if node.id in DANGEROUS_DUNDERS:
                violations.append(
                    AstViolation(
                        code="AST_POLICY_VIOLATION",
                        message=f"Forbidden dunder identifier '{node.id}'.",
                        line=node.lineno,
                        col=node.col_offset,
                    )
                )
        elif isinstance(node, ast.Attribute):
            if node.attr in DANGEROUS_DUNDERS:
                violations.append(
                    AstViolation(
                        code="AST_POLICY_VIOLATION",
                        message=f"Forbidden dunder attribute access '.{node.attr}'.",
                        line=node.lineno,
                        col=node.col_offset,
                    )
                )
            if node.attr in forbidden_set:
                violations.append(
                    AstViolation(
                        code="AST_FORBIDDEN_CALL",
                        message=f"Forbidden call or attribute '.{node.attr}'.",
                        line=node.lineno,
                        col=node.col_offset,
                    )
                )
        elif isinstance(node, ast.Call):
            dotted = _call_name(node.func)
            if dotted:
                leaf = dotted.split(".")[-1]
                if leaf in DANGEROUS_BUILTINS or dotted in forbidden_set or leaf in forbidden_set:
                    violations.append(
                        AstViolation(
                            code="AST_FORBIDDEN_CALL",
                            message=f"Forbidden call '{dotted}'.",
                            line=node.lineno,
                            col=node.col_offset,
                        )
                    )

    if check_full_attention_heuristic:
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.MatMult):
                right_src = ast.unparse(node.right)
                if ".T" in right_src or "transpose" in right_src or "swapaxes" in right_src:
                    warnings.append(
                        f"Line {node.lineno}: matrix multiplication with transposed operand "
                        "may materialize an O(N^2) attention matrix; verified empirically via RSS."
                    )

    missing = sorted(required_set - set(defined_functions))
    for name in missing:
        violations.append(
            AstViolation(
                code="AST_MISSING_ENTRYPOINT",
                message=f"Required top-level function '{name}' is not defined.",
            )
        )

    return AstAuditResult(
        passed=len(violations) == 0,
        violations=violations,
        warnings=warnings,
        defined_functions=defined_functions,
        imports=sorted(set(imports)),
    )


def _call_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _call_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return None
