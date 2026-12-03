"""Measure storage for one dense FP32 attention-score matrix."""

import json
from array import array

TOKEN_LENGTHS = (128, 256)


def allocate_score_matrix(tokens: int) -> dict[str, int]:
    """Allocate one float32 value for every query-key pair."""
    scores = array("f", [0.0]) * (tokens * tokens)
    return {
        "tokens": tokens,
        "entries": len(scores),
        "bytes": len(scores) * scores.itemsize,
    }


def main() -> None:
    runs = [allocate_score_matrix(tokens) for tokens in TOKEN_LENGTHS]
    print(
        json.dumps(
            {
                "experiment": "attention-score-storage",
                "runs": runs,
                "entry_ratio": runs[1]["entries"] / runs[0]["entries"],
                "byte_ratio": runs[1]["bytes"] / runs[0]["bytes"],
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
