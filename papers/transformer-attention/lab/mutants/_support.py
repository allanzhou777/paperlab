"""Shared harness for intentionally incorrect attention implementations."""

import argparse
import json
import math
from pathlib import Path


def collect_metrics(fixture: dict, mutation: str) -> dict[str, float]:
    q = fixture["q"]
    k = fixture["k"]
    v = fixture["v"]
    d_k = fixture["d_k"]
    scores = _scores(q, k, d_k, mutation)
    unmasked_weights = _weights(scores, mutation, causal=False)
    causal_weights = _weights(scores, mutation, causal=True)
    unmasked_output = _multiply_values(unmasked_weights, v)
    causal_output = _multiply_values(causal_weights, v)

    metrics: dict[str, float] = {}
    for prefix, output in (("unmasked", unmasked_output), ("causal", causal_output)):
        for row_index, row in enumerate(output):
            for column_index, value in enumerate(row):
                metrics[f"{prefix}_output_{row_index}_{column_index}"] = value
    for row_index, row in enumerate(causal_weights):
        for column_index in range(row_index + 1, len(row)):
            metrics[f"causal_future_weight_{row_index}_{column_index}"] = row[column_index]
    return metrics


def _scores(
    q: list[list[float]], k: list[list[float]], d_k: int, mutation: str
) -> list[list[float]]:
    left, right = (k, q) if mutation == "wrong-product" else (q, k)
    scale = 1.0 if mutation == "missing-scale" else math.sqrt(d_k)
    return [
        [sum(a * b for a, b in zip(row, column, strict=True)) / scale for column in right]
        for row in left
    ]


def _weights(scores: list[list[float]], mutation: str, *, causal: bool) -> list[list[float]]:
    if causal and mutation == "missing-mask":
        return _row_softmax(scores)
    if causal and mutation == "mask-after-softmax":
        return [
            [value if column <= row else 0.0 for column, value in enumerate(weights)]
            for row, weights in enumerate(_row_softmax(scores))
        ]
    masked = _causal_mask(scores) if causal else scores
    if mutation == "wrong-softmax-axis":
        return _column_softmax(masked)
    return _row_softmax(masked)


def _causal_mask(scores: list[list[float]]) -> list[list[float]]:
    return [
        [value if column <= row else -math.inf for column, value in enumerate(values)]
        for row, values in enumerate(scores)
    ]


def _row_softmax(scores: list[list[float]]) -> list[list[float]]:
    result = []
    for row in scores:
        maximum = max(row)
        exponentials = [math.exp(value - maximum) if math.isfinite(value) else 0.0 for value in row]
        total = sum(exponentials)
        result.append([value / total for value in exponentials])
    return result


def _column_softmax(scores: list[list[float]]) -> list[list[float]]:
    result = [[0.0 for _ in row] for row in scores]
    for column in range(len(scores[0])):
        values = [row[column] for row in scores]
        maximum = max(values)
        exponentials = [
            math.exp(value - maximum) if math.isfinite(value) else 0.0 for value in values
        ]
        total = sum(exponentials)
        for row, value in enumerate(exponentials):
            result[row][column] = value / total
    return result


def _multiply_values(weights: list[list[float]], v: list[list[float]]) -> list[list[float]]:
    return [
        [
            sum(row_weights[index] * v[index][column] for index in range(len(v)))
            for column in range(len(v[0]))
        ]
        for row_weights in weights
    ]


def main(mutation: str) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text())
    payload = {
        "schema_version": 1,
        "run_id": args.run_id,
        "metrics": collect_metrics(fixture, mutation),
    }
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return 0
