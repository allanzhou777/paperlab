"""Show what token 1 can read with and without a causal mask."""

import json

from experiment import scaled_dot_product_attention


def main() -> None:
    # Equal query-key scores make the unmasked weights equal.
    queries = [[1.0], [1.0]]
    keys = [[1.0], [1.0]]
    values = [[2.0], [10.0]]
    result = {"experiment": "two-token-mask"}
    for label, causal in (("without_mask", False), ("with_mask", True)):
        weights, output = scaled_dot_product_attention(queries, keys, values, causal=causal)
        result[label] = {"weights": weights[0], "output": output[0][0]}
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
