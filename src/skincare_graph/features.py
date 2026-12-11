"""Fitur produk dan profil pengguna untuk content-based filtering.

Dua representasi yang dibangun:

1. **Fitur produk** : bahan (biner), brand (one-hot), dan harga (0-1).
2. **Profil user**  : preferensi bahan dari keluhan kulit, tipe kulit, diet,
   status hormonal, dan target budget.

Pemetaan domain di bawah sengaja dibuat eksplisit agar rekomendasi bisa
dijelaskan: "produk ini mengandung bahan yang cocok untuk jerawatmu".
"""

import re
from dataclasses import dataclass

import numpy as np
import pandas as pd

# Keluhan (kolom severity) -> bahan yang relevan beserta bobotnya.
CONCERN_TO_INGREDIENTS: dict[str, dict[str, float]] = {
    "Acne_Severity": {"salicylic_acid": 1.0, "retinol": 0.4},
    "Dryness_Severity": {"hyaluronic_acid": 1.0, "ceramides": 1.0},
    "Pigmentation_Severity": {"vitamin_c": 1.0, "retinol": 0.5},
    "Aging_Severity": {"retinol": 1.0, "vitamin_c": 0.4},
    "Sensitivity_Severity": {"ceramides": 1.0, "hyaluronic_acid": 0.5},
}

# Tipe kulit -> bahan yang disukai.
SKIN_TYPE_TO_INGREDIENTS: dict[str, dict[str, float]] = {
    "oily": {"salicylic_acid": 1.0, "retinol": 0.2},
    "dry": {"hyaluronic_acid": 1.0, "ceramides": 1.0},
    "sensitive": {"ceramides": 1.0, "hyaluronic_acid": 0.4},
    "combination": {"salicylic_acid": 0.6, "hyaluronic_acid": 0.6},
    "normal": {},
}

# Pola makan -> tambahan penekanan pada keluhan tertentu.
DIET_CONCERN_BOOSTS: dict[str, dict[str, float]] = {
    "high_sugar": {"Acne_Severity": 0.30},
    "high_dairy": {"Acne_Severity": 0.25},
    "junk_food": {"Acne_Severity": 0.30},
}

# Status hormonal -> tambahan penekanan pada keluhan tertentu.
HORMONAL_CONCERN_BOOSTS: dict[str, dict[str, float]] = {
    "pcos": {"Acne_Severity": 0.40},
}

# Bahan yang tidak boleh direkomendasikan untuk kondisi tertentu (keamanan).
BLOCKED_INGREDIENTS: dict[str, set[str]] = {
    "pregnant": {"retinol"},
}

# Budget -> target harga ternormalisasi (0 = termurah, 1 = termahal).
BUDGET_TARGET: dict[str, float] = {"low": 0.15, "medium": 0.50, "high": 0.85}

SEVERITY_COLUMNS = tuple(CONCERN_TO_INGREDIENTS)


@dataclass(frozen=True)
class ProductFeatures:
    """Representasi numerik seluruh katalog produk."""

    product_ids: np.ndarray
    ingredient_names: tuple[str, ...]
    ingredient_matrix: np.ndarray  # (n_produk, n_bahan), biner
    ingredient_unit: np.ndarray  # baris sudah dinormalisasi
    brand_names: tuple[str, ...]
    brand_matrix: np.ndarray  # (n_produk, n_brand), one-hot
    price_raw: np.ndarray
    price_norm: np.ndarray  # (n_produk,), 0-1
    content_similarity: np.ndarray  # (n_produk, n_produk)


@dataclass(frozen=True)
class UserProfiles:
    """Profil preferensi konten untuk setiap pengguna."""

    user_ids: np.ndarray
    id_to_index: dict[int, int]
    preference: np.ndarray  # (n_user, n_bahan), vektor unit
    budget_target: np.ndarray  # (n_user,)
    blocked: np.ndarray  # (n_user, n_bahan), boolean


def canonical_ingredient(name: str) -> str:
    """Ubah nama bahan menjadi kunci kanonik (huruf kecil, garis bawah)."""

    cleaned = name.strip().lower()
    return re.sub(r"[\s\-]+", "_", cleaned)


def split_ingredients(value: object) -> list[str]:
    """Pecah string ``A|B|C`` menjadi daftar bahan kanonik tanpa duplikat."""

    if value is None or (isinstance(value, float) and np.isnan(value)):
        return []
    tokens = (canonical_ingredient(part) for part in str(value).split("|"))
    return [token for token in dict.fromkeys(tokens) if token]


def build_product_features(
    products: pd.DataFrame,
    weight_ingredient: float = 0.70,
    weight_brand: float = 0.15,
    weight_price: float = 0.15,
) -> ProductFeatures:
    """Bangun matriks fitur produk dari kolom Brand, Price, dan Ingredients."""

    frame = products.reset_index(drop=True).copy()
    product_ids = frame["Product_ID"].to_numpy()

    ingredient_lists = frame["Ingredients"].map(split_ingredients)
    ingredient_names = tuple(
        sorted({name for tokens in ingredient_lists for name in tokens})
    )
    ingredient_index = {name: i for i, name in enumerate(ingredient_names)}

    ingredient_matrix = np.zeros(
        (len(frame), len(ingredient_names)), dtype=np.float32
    )
    for row, tokens in enumerate(ingredient_lists):
        for token in tokens:
            ingredient_matrix[row, ingredient_index[token]] = 1.0

    row_norm = np.linalg.norm(ingredient_matrix, axis=1, keepdims=True)
    row_norm[row_norm == 0] = 1.0
    ingredient_unit = ingredient_matrix / row_norm

    brand_series = frame["Brand"].fillna("unknown").astype(str)
    brand_names = tuple(sorted(brand_series.unique()))
    brand_index = {name: i for i, name in enumerate(brand_names)}
    brand_matrix = np.zeros((len(frame), len(brand_names)), dtype=np.float32)
    for row, brand in enumerate(brand_series):
        brand_matrix[row, brand_index[brand]] = 1.0

    price_raw = frame["Price"].astype(float).to_numpy(dtype=np.float32)
    price_min, price_max = float(price_raw.min()), float(price_raw.max())
    if price_max > price_min:
        price_norm = (price_raw - price_min) / (price_max - price_min)
    else:
        price_norm = np.full(len(frame), 0.5, dtype=np.float32)

    # Kemiripan antar produk: Jaccard bahan + brand sama + harga mirip.
    overlap = ingredient_matrix @ ingredient_matrix.T
    counts = ingredient_matrix.sum(axis=1)
    union = counts[:, None] + counts[None, :] - overlap
    jaccard = np.divide(overlap, union, out=np.zeros_like(overlap), where=union > 0)

    same_brand = brand_matrix @ brand_matrix.T
    price_similarity = 1.0 - np.abs(price_norm[:, None] - price_norm[None, :])

    similarity = (
        weight_ingredient * jaccard
        + weight_brand * same_brand
        + weight_price * price_similarity
    )
    np.fill_diagonal(similarity, 0.0)

    return ProductFeatures(
        product_ids=product_ids,
        ingredient_names=ingredient_names,
        ingredient_matrix=ingredient_matrix,
        ingredient_unit=ingredient_unit,
        brand_names=brand_names,
        brand_matrix=brand_matrix,
        price_raw=price_raw,
        price_norm=price_norm,
        content_similarity=similarity.astype(np.float32),
    )


def build_user_profiles(users: pd.DataFrame, features: ProductFeatures) -> UserProfiles:
    """Bangun profil preferensi bahan untuk setiap pengguna."""

    frame = users.reset_index(drop=True).copy()
    user_ids = frame["User_ID"].to_numpy()
    id_to_index = {int(uid): position for position, uid in enumerate(user_ids)}
    ingredient_index = {name: i for i, name in enumerate(features.ingredient_names)}
    n_ingredients = len(features.ingredient_names)

    # Normalisasi tiap kolom severity ke rentang 0-1.
    severities = frame.copy()
    for column in SEVERITY_COLUMNS:
        values = severities[column].fillna(0.0).astype(float).to_numpy()
        maximum = float(values.max()) if values.size else 0.0
        severities[column] = values / maximum if maximum > 0 else 0.0

    concern_vectors: dict[str, np.ndarray] = {}
    for concern, weights in CONCERN_TO_INGREDIENTS.items():
        vector = np.zeros(n_ingredients, dtype=np.float32)
        for ingredient, weight in weights.items():
            if ingredient in ingredient_index:
                vector[ingredient_index[ingredient]] = weight
        concern_vectors[concern] = vector

    preference = np.zeros((len(frame), n_ingredients), dtype=np.float32)
    budget_target = np.zeros(len(frame), dtype=np.float32)
    blocked = np.zeros((len(frame), n_ingredients), dtype=bool)

    for position in range(len(frame)):
        row = frame.iloc[position]
        severity_row = severities.iloc[position]

        vector = np.zeros(n_ingredients, dtype=np.float32)
        for concern, concern_vector in concern_vectors.items():
            vector += float(severity_row[concern]) * concern_vector

        skin_type = str(row.get("Skin_Type", "")).strip().lower()
        for ingredient, weight in SKIN_TYPE_TO_INGREDIENTS.get(skin_type, {}).items():
            if ingredient in ingredient_index:
                vector[ingredient_index[ingredient]] += weight

        diet = str(row.get("Diet", "")).strip().lower()
        for concern, boost in DIET_CONCERN_BOOSTS.get(diet, {}).items():
            vector += boost * concern_vectors[concern]

        hormonal = str(row.get("Hormonal_Status", "")).strip().lower()
        for concern, boost in HORMONAL_CONCERN_BOOSTS.get(hormonal, {}).items():
            vector += boost * concern_vectors[concern]

        norm = float(np.linalg.norm(vector))
        preference[position] = vector / norm if norm > 0 else vector

        budget_level = str(row.get("Budget_Level", "")).strip().lower()
        budget_target[position] = BUDGET_TARGET.get(budget_level, 0.5)

        for ingredient in BLOCKED_INGREDIENTS.get(hormonal, set()):
            if ingredient in ingredient_index:
                blocked[position, ingredient_index[ingredient]] = True

    return UserProfiles(
        user_ids=user_ids,
        id_to_index=id_to_index,
        preference=preference,
        budget_target=budget_target,
        blocked=blocked,
    )
