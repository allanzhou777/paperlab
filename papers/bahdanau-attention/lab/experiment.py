import argparse
import json
import math
from pathlib import Path


def main(*, uniform: bool = False) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text())

    state_projection = _matrix_vector(fixture["state_weights"], fixture["decoder_state"])
    energies = []
    for annotation in fixture["annotations"]:
        annotation_projection = _matrix_vector(fixture["annotation_weights"], annotation)
        hidden = [
            math.tanh(state_value + annotation_value)
            for state_value, annotation_value in zip(
                state_projection, annotation_projection, strict=True
            )
        ]
        energies.append(_dot(fixture["energy_weights"], hidden))

    alignment = [1 / len(energies)] * len(energies) if uniform else _softmax(energies)
    context = [
        sum(
            weight * annotation[column]
            for weight, annotation in zip(alignment, fixture["annotations"], strict=True)
        )
        for column in range(len(fixture["annotations"][0]))
    ]
    metrics = {f"energy_{index}": value for index, value in enumerate(energies)}
    metrics.update({f"alignment_{index}": value for index, value in enumerate(alignment)})
    metrics.update({f"context_{index}": value for index, value in enumerate(context)})
    args.output.write_text(
        json.dumps({"schema_version": 1, "run_id": args.run_id, "metrics": metrics})
    )


def _matrix_vector(matrix: list[list[float]], vector: list[float]) -> list[float]:
    return [sum(value * vector[index] for index, value in enumerate(row)) for row in matrix]


def _dot(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


def _softmax(values: list[float]) -> list[float]:
    maximum = max(values)
    exponentials = [math.exp(value - maximum) for value in values]
    total = sum(exponentials)
    return [value / total for value in exponentials]


if __name__ == "__main__":
    main()
