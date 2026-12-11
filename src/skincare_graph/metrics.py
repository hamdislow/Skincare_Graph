"""Metrik evaluasi top-N dan fungsi evaluasi model rekomendasi.

Metrik yang dipakai:

- **Precision@K** : berapa persen dari K rekomendasi yang relevan
- **Recall@K**    : berapa persen item relevan yang berhasil ditemukan
- **NDCG@K**      : kualitas urutan rekomendasi
- **HitRate@K**   : apakah minimal satu rekomendasi relevan
- **Coverage**    : berapa persen katalog yang pernah direkomendasikan
"""

import time

import numpy as np
import pandas as pd

from .models import Recommender


def precision_at_k(recommended: list[int], relevant: set[int], k: int) -> float:
    if k <= 0:
        return 0.0
    return len(set(recommended[:k]) & relevant) / k


def recall_at_k(recommended: list[int], relevant: set[int], k: int) -> float:
    if not relevant:
        return 0.0
    return len(set(recommended[:k]) & relevant) / len(relevant)


def hit_rate_at_k(recommended: list[int], relevant: set[int], k: int) -> float:
    return 1.0 if set(recommended[:k]) & relevant else 0.0


def ndcg_at_k(recommended: list[int], relevant: set[int], k: int) -> float:
    if not relevant:
        return 0.0
    dcg = sum(
        1.0 / np.log2(rank + 2)
        for rank, item in enumerate(recommended[:k])
        if item in relevant
    )
    ideal = sum(1.0 / np.log2(rank + 2) for rank in range(min(len(relevant), k)))
    return float(dcg / ideal) if ideal > 0 else 0.0


def evaluate(
    model: Recommender,
    test: pd.DataFrame,
    k: int = 10,
    threshold: float = 4.0,
) -> dict[str, float]:
    """Hitung ringkasan metrik satu model pada data uji.

    Hanya baris uji dengan rating >= ``threshold`` yang dianggap relevan.
    Satu baris uji per pengguna (hasil leave-one-out).
    """

    relevant_rows = test[test["User_Rating"] >= threshold]
    rows: list[dict[str, float]] = []
    recommended_catalog: set[int] = set()
    started = time.perf_counter()

    for user_id, group in relevant_rows.groupby("User_ID", sort=False):
        recommended = model.top_k(int(user_id), k=k)
        relevant = set(group["Product_ID"].astype(int))
        recommended_catalog.update(recommended)

        rows.append(
            {
                "precision": precision_at_k(recommended, relevant, k),
                "recall": recall_at_k(recommended, relevant, k),
                "ndcg": ndcg_at_k(recommended, relevant, k),
                "hit_rate": hit_rate_at_k(recommended, relevant, k),
            }
        )

    per_user = pd.DataFrame(rows)
    n_products = len(model.product_ids)
    return {
        f"precision@{k}": float(per_user["precision"].mean()),
        f"recall@{k}": float(per_user["recall"].mean()),
        f"ndcg@{k}": float(per_user["ndcg"].mean()),
        f"hit_rate@{k}": float(per_user["hit_rate"].mean()),
        "coverage": len(recommended_catalog) / n_products if n_products else 0.0,
        "n_users": int(len(per_user)),
        "seconds": round(time.perf_counter() - started, 2),
    }


def evaluate_all(
    models: dict[str, Recommender],
    test: pd.DataFrame,
    k: int = 10,
    threshold: float = 4.0,
) -> pd.DataFrame:
    """Evaluasi beberapa model lalu kembalikan tabel perbandingan."""

    rows = [
        {"model": name, **evaluate(model, test, k=k, threshold=threshold)}
        for name, model in models.items()
    ]
    return (
        pd.DataFrame(rows)
        .set_index("model")
        .sort_values(f"ndcg@{k}", ascending=False)
    )
