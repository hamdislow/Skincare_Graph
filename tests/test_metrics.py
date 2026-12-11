import numpy as np
import pandas as pd
import pytest

from skincare_graph.metrics import (
    evaluate,
    evaluate_all,
    hit_rate_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


class DummyModel:
    """Model palsu untuk menguji fungsi evaluasi tanpa menghitung skor."""

    product_ids = np.arange(1, 6)

    def __init__(self, recommendations: dict[int, list[int]]):
        self.recommendations = recommendations

    def top_k(self, user_id: int, k: int = 10) -> list[int]:
        return self.recommendations[int(user_id)][:k]


@pytest.fixture
def test_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "User_ID": [1, 2, 3],
            "Product_ID": [1, 5, 2],
            "User_Rating": [5.0, 3.0, 4.0],  # user 2 tidak relevan
        }
    )


def test_ranking_metrics():
    recommended = [1, 2, 3]
    relevant = {3}

    assert precision_at_k(recommended, relevant, 3) == pytest.approx(1 / 3)
    assert recall_at_k(recommended, relevant, 3) == pytest.approx(1.0)
    assert hit_rate_at_k(recommended, relevant, 3) == pytest.approx(1.0)
    # item relevan di posisi ke-3 (indeks 2) -> 1/log2(4) = 0.5
    assert ndcg_at_k(recommended, relevant, 3) == pytest.approx(0.5)


def test_metrics_handle_misses():
    assert precision_at_k([1, 2], {3}, 2) == 0.0
    assert recall_at_k([1, 2], {3}, 2) == 0.0
    assert ndcg_at_k([1, 2], {3}, 2) == 0.0


def test_evaluate_ignores_test_rows_below_threshold(test_frame):
    model = DummyModel({1: [2, 1], 2: [5], 3: [3, 4]})

    summary = evaluate(model, test_frame, k=2)

    assert summary["n_users"] == 2  # user 2 ratingnya 3.0 < 4.0
    assert summary["precision@2"] == pytest.approx(0.25)
    assert summary["recall@2"] == pytest.approx(0.5)
    assert summary["hit_rate@2"] == pytest.approx(0.5)
    assert summary["ndcg@2"] == pytest.approx((1 / np.log2(3)) / 2)
    assert summary["coverage"] == pytest.approx(4 / 5)


def test_evaluate_all_sorts_by_ndcg(test_frame):
    models = {
        "buruk": DummyModel({1: [3, 4], 3: [3, 4]}),
        "bagus": DummyModel({1: [1, 2], 3: [2, 3]}),
    }

    table = evaluate_all(models, test_frame, k=2)

    assert list(table.index) == ["bagus", "buruk"]
    assert table.loc["bagus", "ndcg@2"] > table.loc["buruk", "ndcg@2"]
