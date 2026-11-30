import argparse
import json
from pathlib import Path


def main(*, use_shortcut: bool = True) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text())

    hidden = _relu(_affine(fixture["weight_1"], fixture["input"], fixture["bias_1"]))
    residual = _affine(fixture["weight_2"], hidden, fixture["bias_2"])
    shortcut = fixture["input"] if use_shortcut else [0.0] * len(residual)
    preactivation = [
        residual_value + shortcut_value
        for residual_value, shortcut_value in zip(residual, shortcut, strict=True)
    ]
    output = _relu(preactivation)
    metrics = {f"residual_{index}": value for index, value in enumerate(residual)}
    metrics.update({f"preactivation_{index}": value for index, value in enumerate(preactivation)})
    metrics.update({f"output_{index}": value for index, value in enumerate(output)})
    args.output.write_text(
        json.dumps({"schema_version": 1, "run_id": args.run_id, "metrics": metrics})
    )


def _affine(matrix: list[list[float]], vector: list[float], bias: list[float]) -> list[float]:
    return [
        sum(value * vector[index] for index, value in enumerate(row)) + bias[row_index]
        for row_index, row in enumerate(matrix)
    ]


def _relu(vector: list[float]) -> list[float]:
    return [max(0.0, value) for value in vector]


if __name__ == "__main__":
    main()
