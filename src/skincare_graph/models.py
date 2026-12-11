"""Model rekomendasi: popularitas, CBF, collaborative filtering, dan hybrid.

Semua model memakai antarmuka yang sama:

- ``model.score(user_id)`` : skor untuk semua produk (produk terlarang = -inf)
- ``model.top_k(user_id)`` : daftar ``Product_ID`` teratas

Dengan begitu, notebook cukup mengganti objek model tanpa mengubah kode
evaluasi.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import sparse

from .features import ProductFeatures, UserProfiles

# Parameter yang dipakai seluruh eksperimen.
RATING_THRESHOLD = 4.0  # rating dianggap "suka"
COLD_START_MAX_RATINGS = 2  # di bawah ini CBF memakai profil saja
ALPHA_CBF = 0.6  # bobot item-content vs profil di dalam CBF
BETA_HYBRID = 0.15  # bobot CF vs CBF pada model hybrid
K_NEIGHBORS = 50  # jumlah tetangga pada user-based CF
SHRINKAGE = 10.0  # penalti item-item similarity
PROFILE_PRICE_WEIGHT = 0.15  # bobot harga pada skor profil


def build_binary_matrix(
    frame: pd.DataFrame,
    user_position: dict[int, int],
    product_position: dict[int, int],
    shape: tuple[int, int],
) -> sparse.csr_matrix:
    """Matriks 0/1 dari interaksi (baris = user, kolom = produk)."""

    rows = frame["User_ID"].map(user_position).to_numpy()
    cols = frame["Product_ID"].map(product_position).to_numpy()
    data = np.ones(len(frame), dtype=np.float32)
    return sparse.csr_matrix((data, (rows, cols)), shape=shape)


def build_rating_matrix(
    frame: pd.DataFrame,
    user_position: dict[int, int],
    product_position: dict[int, int],
    shape: tuple[int, int],
) -> sparse.csr_matrix:
    """Matriks rating (baris = user, kolom = produk)."""

    rows = frame["User_ID"].map(user_position).to_numpy()
    cols = frame["Product_ID"].map(product_position).to_numpy()
    data = frame["User_Rating"].to_numpy(dtype=np.float32)
    return sparse.csr_matrix((data, (rows, cols)), shape=shape)


def build_popularity(
    train: pd.DataFrame,
    product_ids: np.ndarray,
    global_mean: float | None = None,
) -> np.ndarray:
    """Rata-rata rating tiap produk; produk tanpa rating diisi rata-rata global."""

    if global_mean is None:
        global_mean = float(train["User_Rating"].mean())
    series = train.groupby("Product_ID")["User_Rating"].mean().reindex(product_ids)
    return series.fillna(global_mean).to_numpy(dtype=np.float32)


def _normalize_row(row: np.ndarray) -> np.ndarray:
    """Bagi satu baris dengan nilai maksimumnya (skala 0-1)."""

    row = np.asarray(row, dtype=np.float32)
    maximum = float(np.max(row)) if row.size else 0.0
    return row / maximum if maximum > 0 else row.copy()


def _normalize_rows(matrix: np.ndarray) -> np.ndarray:
    """Normalisasi setiap baris matriks dengan nilai maksimum barisnya."""

    maxima = np.max(matrix, axis=1, keepdims=True)
    maxima[maxima <= 0] = 1.0
    return (matrix / maxima).astype(np.float32)


@dataclass(frozen=True)
class Scope:
    """Cakupan data: daftar user/produk dan sel yang tidak boleh direkomendasikan.

    Sel terlarang = produk yang sudah dirating di data latih + produk yang
    mengandung bahan berbahaya untuk kondisi user (mis. retinol untuk ibu hamil).
    """

    user_ids: np.ndarray
    product_ids: np.ndarray
    user_position: dict[int, int]
    excluded: np.ndarray  # (n_user, n_produk), boolean

    @classmethod
    def build(
        cls,
        users: pd.DataFrame,
        products: pd.DataFrame,
        train: pd.DataFrame,
        features: ProductFeatures,
        profiles: UserProfiles,
    ) -> "Scope":
        user_ids = users["User_ID"].to_numpy()
        product_ids = products["Product_ID"].to_numpy()
        user_position = {int(uid): i for i, uid in enumerate(user_ids)}
        product_position = {int(pid): i for i, pid in enumerate(product_ids)}

        rated = build_binary_matrix(
            train,
            user_position,
            product_position,
            (len(user_ids), len(product_ids)),
        ).toarray().astype(bool)

        blocked = (
            profiles.blocked.astype(np.float32) @ features.ingredient_matrix.T
        ) > 0

        return cls(
            user_ids=user_ids,
            product_ids=product_ids,
            user_position=user_position,
            excluded=rated | blocked,
        )


class Recommender:
    """Antarmuka dasar semua model rekomendasi."""

    def __init__(self, scope: Scope):
        self.scope = scope
        self.product_ids = scope.product_ids

    def raw_scores(self, user_id: int) -> np.ndarray:
        """Skor mentah satu user sebelum masking."""

        raise NotImplementedError

    def score(self, user_id: int) -> np.ndarray:
        """Skor semua produk; sel terlarang diberi nilai -inf."""

        position = self.scope.user_position[int(user_id)]
        scores = np.array(self.raw_scores(user_id), dtype=np.float32, copy=True)
        scores[self.scope.excluded[position]] = -np.inf
        return scores

    def top_k(self, user_id: int, k: int = 10) -> list[int]:
        """Kembalikan ``k`` Product_ID dengan skor tertinggi."""

        scores = self.score(user_id)
        finite = np.flatnonzero(np.isfinite(scores))
        if finite.size == 0:
            return []
        best = finite[np.argsort(-scores[finite])[:k]]
        return [int(self.product_ids[i]) for i in best]


class Popularity(Recommender):
    """Baseline: urutkan produk berdasarkan rata-rata rating di data latih."""

    def __init__(self, train: pd.DataFrame, scope: Scope):
        super().__init__(scope)
        self.quality = build_popularity(train, scope.product_ids)

    def raw_scores(self, user_id: int) -> np.ndarray:
        return self.quality


class CBF(Recommender):
    """Content-based filtering: kemiripan produk + kecocokan profil user."""

    def __init__(
        self,
        train: pd.DataFrame,
        features: ProductFeatures,
        profiles: UserProfiles,
        scope: Scope,
        alpha: float = ALPHA_CBF,
    ):
        super().__init__(scope)
        n_users = len(scope.user_ids)
        n_products = len(scope.product_ids)
        product_position = {int(pid): i for i, pid in enumerate(scope.product_ids)}
        shape = (n_users, n_products)

        rated = build_binary_matrix(
            train, scope.user_position, product_position, shape
        )
        liked = build_binary_matrix(
            train[train["User_Rating"] >= RATING_THRESHOLD],
            scope.user_position,
            product_position,
            shape,
        )
        n_ratings = np.asarray(rated.sum(axis=1)).ravel()
        n_liked = np.asarray(liked.sum(axis=1)).ravel()

        # Skor profil: kecocokan bahan + kedekatan harga dengan budget.
        cosine = features.ingredient_unit @ profiles.preference.T
        budget_score = 1.0 - np.abs(
            features.price_norm[:, None] - profiles.budget_target[None, :]
        )
        profile_score = (
            (1.0 - PROFILE_PRICE_WEIGHT) * cosine
            + PROFILE_PRICE_WEIGHT * budget_score
        )
        self.profile_score = profile_score.T.astype(np.float32)

        # Skor item: rata-rata kemiripan dengan produk yang disukai user.
        item_sum = liked @ features.content_similarity
        counts = n_liked[:, None].astype(np.float32)
        self.item_score = np.divide(
            item_sum, counts, out=np.zeros_like(item_sum), where=counts > 0
        )

        item_norm = _normalize_rows(self.item_score)
        profile_norm = _normalize_rows(self.profile_score)

        use_item = (n_ratings >= COLD_START_MAX_RATINGS) & (n_liked > 0)
        weight = np.where(use_item, alpha, 0.0).astype(np.float32)[:, None]

        final = weight * item_norm + (1.0 - weight) * profile_norm
        empty_rows = final.max(axis=1) <= 0
        final[empty_rows] = build_popularity(train, scope.product_ids)
        self.matrix = final.astype(np.float32)

    def raw_scores(self, user_id: int) -> np.ndarray:
        return self.matrix[self.scope.user_position[int(user_id)]]


class ItemCF(Recommender):
    """Item-based collaborative filtering (adjusted cosine)."""

    def __init__(
        self,
        train: pd.DataFrame,
        scope: Scope,
        shrinkage: float = SHRINKAGE,
    ):
        super().__init__(scope)
        n_users = len(scope.user_ids)
        n_products = len(scope.product_ids)
        product_position = {int(pid): i for i, pid in enumerate(scope.product_ids)}
        shape = (n_users, n_products)

        rated = build_binary_matrix(
            train, scope.user_position, product_position, shape
        )
        ratings = build_rating_matrix(
            train, scope.user_position, product_position, shape
        )

        global_mean = float(train["User_Rating"].mean())
        mean_series = train.groupby("User_ID")["User_Rating"].mean()
        self.user_mean = np.array(
            [mean_series.get(uid, global_mean) for uid in scope.user_ids],
            dtype=np.float32,
        )

        # Kurangi rating dengan rata-rata user; hanya pada sel yang terisi.
        mean_matrix = sparse.diags(self.user_mean) @ rated
        centered = (ratings - mean_matrix).tocsr()

        column_norm = np.sqrt(
            np.asarray(centered.multiply(centered).sum(axis=0)).ravel()
        )
        similarity = (centered.T @ centered).toarray()
        denominator = np.outer(column_norm, column_norm)
        similarity = np.divide(
            similarity,
            denominator,
            out=np.zeros_like(similarity),
            where=denominator > 0,
        )

        common = (rated.T @ rated).toarray()
        similarity *= common / (common + shrinkage)
        np.fill_diagonal(similarity, 0.0)
        similarity = similarity.astype(np.float32)

        numerator = centered @ similarity
        abs_similarity = np.abs(similarity)
        weight = rated @ abs_similarity
        observed = weight > 0

        raw = np.divide(
            numerator,
            weight,
            out=np.zeros_like(numerator, dtype=np.float32),
            where=observed,
        )
        prediction = np.asarray(raw + self.user_mean[:, None], dtype=np.float32)

        # Produk tanpa bukti co-rating tidak diberi skor (bisa menyesatkan).
        prediction[~observed] = -np.inf
        empty_rows = ~observed.any(axis=1)
        prediction[empty_rows] = build_popularity(train, scope.product_ids)
        self.matrix = prediction

    def raw_scores(self, user_id: int) -> np.ndarray:
        return self.matrix[self.scope.user_position[int(user_id)]]


class UserCF(Recommender):
    """User-based collaborative filtering dengan kandidat berbasis item."""

    def __init__(
        self,
        train: pd.DataFrame,
        scope: Scope,
        k_neighbors: int = K_NEIGHBORS,
    ):
        super().__init__(scope)
        self.n_users = len(scope.user_ids)
        self.n_products = len(scope.product_ids)
        product_position = {int(pid): i for i, pid in enumerate(scope.product_ids)}
        self.k_neighbors = k_neighbors
        self.popularity = build_popularity(train, scope.product_ids)

        self.user_items: list[dict[int, float]] = [dict() for _ in range(self.n_users)]
        item_users: dict[int, list[tuple[int, float]]] = {}

        for user_id, product_id, rating in train[
            ["User_ID", "Product_ID", "User_Rating"]
        ].itertuples(index=False):
            u = scope.user_position[int(user_id)]
            p = product_position[int(product_id)]
            self.user_items[u][p] = float(rating)
            item_users.setdefault(p, []).append((u, float(rating)))

        self.item_users = {
            p: (
                np.asarray([pair[0] for pair in pairs], dtype=np.int32),
                np.asarray([pair[1] for pair in pairs], dtype=np.float32),
            )
            for p, pairs in item_users.items()
        }

        global_mean = float(train["User_Rating"].mean())
        mean_series = train.groupby("User_ID")["User_Rating"].mean()
        self.user_mean = np.array(
            [mean_series.get(uid, global_mean) for uid in scope.user_ids],
            dtype=np.float32,
        )

        self.user_norm = np.zeros(self.n_users, dtype=np.float32)
        for u, items in enumerate(self.user_items):
            if items:
                values = np.asarray(list(items.values()), dtype=np.float32)
                self.user_norm[u] = float(
                    np.sqrt(np.sum((values - self.user_mean[u]) ** 2))
                )

    def raw_scores(self, user_id: int) -> np.ndarray:
        u = self.scope.user_position[int(user_id)]
        rated = self.user_items[u]
        if not rated:
            return self.popularity.copy()

        candidate_arrays = [self.item_users[p][0] for p in rated if p in self.item_users]
        if not candidate_arrays:
            return self.popularity.copy()

        candidates = np.unique(np.concatenate(candidate_arrays))
        position = np.full(self.n_users, -1, dtype=np.int32)
        position[candidates] = np.arange(len(candidates), dtype=np.int32)

        dot = np.zeros(len(candidates), dtype=np.float64)
        common = np.zeros(len(candidates), dtype=np.int32)
        mean_u = self.user_mean[u]

        for product, rating in rated.items():
            if product not in self.item_users:
                continue
            users_p, ratings_p = self.item_users[product]
            positions = position[users_p]
            mask = positions >= 0
            positions = positions[mask]
            dot[positions] += (
                ratings_p[mask] - self.user_mean[users_p[mask]]
            ) * (rating - mean_u)
            common[positions] += 1

        similarity = dot / np.maximum(
            self.user_norm[u] * self.user_norm[candidates], 1e-12
        )
        similarity[common < 1] = 0.0
        similarity[candidates == u] = 0.0

        order = np.argsort(-similarity)[: self.k_neighbors]
        order = order[similarity[order] > 0]
        if len(order) == 0:
            return self.popularity.copy()

        numerator = np.zeros(self.n_products, dtype=np.float64)
        denominator = np.zeros(self.n_products, dtype=np.float64)

        for idx in order:
            neighbor = candidates[idx]
            weight = similarity[idx]
            for product, rating in self.user_items[neighbor].items():
                if product in rated:
                    continue
                numerator[product] += weight * (rating - self.user_mean[neighbor])
                denominator[product] += abs(weight)

        prediction = np.full(self.n_products, -np.inf, dtype=np.float32)
        observed = denominator > 0
        prediction[observed] = (
            mean_u + numerator[observed] / denominator[observed]
        ).astype(np.float32)

        if not np.isfinite(prediction).any():
            return self.popularity.copy()
        return prediction


class Hybrid(Recommender):
    """Gabungan CBF dan item-based CF: ``beta * CF + (1 - beta) * CBF``."""

    def __init__(self, cbf: CBF, cf: ItemCF, beta: float = BETA_HYBRID):
        super().__init__(cbf.scope)
        self.cbf = cbf
        self.cf = cf
        self.beta = beta

    def raw_scores(self, user_id: int) -> np.ndarray:
        cbf_scores = _normalize_row(self.cbf.raw_scores(user_id))
        cf_scores = _normalize_row(self.cf.raw_scores(user_id))
        if self.beta == 0.0:
            return cbf_scores
        if self.beta == 1.0:
            return cf_scores
        return (self.beta * cf_scores + (1.0 - self.beta) * cbf_scores).astype(
            np.float32
        )


class HybridPrior(Hybrid):
    """Hybrid yang menambahkan prior kualitas produk (rata-rata rating).

    Rumus::

        (1 - beta) * ((1 - gamma) * CBF + gamma * kualitas) + beta * CF
    """

    def __init__(
        self,
        cbf: CBF,
        cf: ItemCF,
        quality: np.ndarray,
        gamma: float,
        beta: float,
    ):
        super().__init__(cbf, cf, beta=beta)
        maximum = float(np.max(quality)) if quality.size else 0.0
        self.quality = quality / maximum if maximum > 0 else quality
        self.gamma = gamma

    def raw_scores(self, user_id: int) -> np.ndarray:
        cbf_scores = _normalize_row(self.cbf.raw_scores(user_id))
        cf_scores = _normalize_row(self.cf.raw_scores(user_id))
        content = (1.0 - self.gamma) * cbf_scores + self.gamma * self.quality
        if self.beta == 0.0:
            return content.astype(np.float32)
        return ((1.0 - self.beta) * content + self.beta * cf_scores).astype(
            np.float32
        )
