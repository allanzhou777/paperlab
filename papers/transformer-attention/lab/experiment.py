"""Tiny standard-library implementation of Transformer scaled dot-product attention."""

import argparse
import json
import math
from pathlib import Path


def scaled_dot_product_attention(
    q: list[list[float]],
    k: list[list[float]],
    v: list[list[float]],
    *,
    causal: bool,
) -> tuple[list[list[float]], list[list[float]]]:
    d_k = len(q[0])
    scale = math.sqrt(d_k)
    scores = [
        [sum(left * right for left, right in zip(query, key, strict=True)) / scale for key in k]
        for query in q
    ]
    weights = [
        _row_softmax(row, row_index if causal else None) for row_index, row in enumerate(scores)
    ]
    output = [
        [
            sum(row_weights[value_index] * v[value_index][column] for value_index in range(len(v)))
            for column in range(len(v[0]))
        ]
        for row_weights in weights
    ]
    return weights, output


def _row_softmax(row: list[float], causal_limit: int | None) -> list[float]:
    masked = [
        value if causal_limit is None or index <= causal_limit else -math.inf
        for index, value in enumerate(row)
    ]
    maximum = max(masked)
    exponentials = [math.exp(value - maximum) if math.isfinite(value) else 0.0 for value in masked]
    denominator = sum(exponentials)
    return [value / denominator for value in exponentials]


def collect_metrics(fixture: dict) -> dict[str, float]:
    q = fixture["q"]
    k = fixture["k"]
    v = fixture["v"]
    _validate_dimensions(q, k, v, fixture["d_k"])
    _, unmasked_output = scaled_dot_product_attention(q, k, v, causal=False)
    causal_weights, causal_output = scaled_dot_product_attention(q, k, v, causal=True)

    metrics: dict[str, float] = {}
    for prefix, output in (("unmasked", unmasked_output), ("causal", causal_output)):
        for row_index, row in enumerate(output):
            for column_index, value in enumerate(row):
                metrics[f"{prefix}_output_{row_index}_{column_index}"] = value
    for row_index, row in enumerate(causal_weights):
        for column_index in range(row_index + 1, len(row)):
            metrics[f"causal_future_weight_{row_index}_{column_index}"] = row[column_index]
    return metrics


def _validate_dimensions(q: list, k: list, v: list, d_k: int) -> None:
    if not q or not k or not v or len(q) != len(k) or len(k) != len(v):
        raise ValueError("Q, K, and V must be non-empty with equal row counts")
    if any(len(row) != d_k for row in q) or any(len(row) != d_k for row in k):
        raise ValueError("Q and K widths must equal d_k")
    value_width = len(v[0])
    if value_width == 0 or any(len(row) != value_width for row in v):
        raise ValueError("V must be a non-empty rectangular matrix")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()

    fixture = json.loads(args.fixture.read_text())
    payload = {"schema_version": 1, "run_id": args.run_id, "metrics": collect_metrics(fixture)}
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
