import math


def test_symmetric_identity_scores_cannot_distinguish_softmax_axis() -> None:
    scale = math.sqrt(2)
    scores = [[1 / scale, 0.0], [0.0, 1 / scale]]

    assert _row_softmax(scores) == _column_softmax(scores)


def _row_softmax(values: list[list[float]]) -> list[list[float]]:
    return [_softmax(row) for row in values]


def _column_softmax(values: list[list[float]]) -> list[list[float]]:
    columns = [_softmax([values[row][column] for row in range(2)]) for column in range(2)]
    return [[columns[column][row] for column in range(2)] for row in range(2)]


def _softmax(values: list[float]) -> list[float]:
    exponentials = [math.exp(value) for value in values]
    total = sum(exponentials)
    return [value / total for value in exponentials]
