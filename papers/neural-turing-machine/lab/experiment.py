import argparse
import json
import math
from pathlib import Path


def main(*, sharpen: bool = True) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text())

    scores = [fixture["strength"] * _cosine(fixture["key"], row) for row in fixture["memory"]]
    content = _softmax(scores)
    gate = fixture["interpolation_gate"]
    interpolated = [
        gate * current + (1 - gate) * previous
        for current, previous in zip(content, fixture["previous_weighting"], strict=True)
    ]
    shifted = _circular_convolution(interpolated, fixture["shift_weighting"])
    gamma = fixture["sharpening"] if sharpen else 1.0
    powered = [value**gamma for value in shifted]
    weights = [value / sum(powered) for value in powered]
    read = [
        sum(weight * row[column] for weight, row in zip(weights, fixture["memory"], strict=True))
        for column in range(len(fixture["memory"][0]))
    ]
    metrics = {f"content_{index}": value for index, value in enumerate(content)}
    metrics.update({f"weight_{index}": value for index, value in enumerate(weights)})
    metrics.update({f"read_{index}": value for index, value in enumerate(read)})
    args.output.write_text(
        json.dumps({"schema_version": 1, "run_id": args.run_id, "metrics": metrics})
    )


def _cosine(left: list[float], right: list[float]) -> float:
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        raise ValueError("cosine inputs must be nonzero")
    return numerator / (left_norm * right_norm)


def _softmax(values: list[float]) -> list[float]:
    maximum = max(values)
    exponentials = [math.exp(value - maximum) for value in values]
    total = sum(exponentials)
    return [value / total for value in exponentials]


def _circular_convolution(weighting: list[float], shifts: list[float]) -> list[float]:
    radius = len(shifts) // 2
    return [
        sum(
            weighting[(index - offset) % len(weighting)] * shifts[shift_index]
            for shift_index, offset in enumerate(range(-radius, radius + 1))
        )
        for index in range(len(weighting))
    ]


if __name__ == "__main__":
    main()
