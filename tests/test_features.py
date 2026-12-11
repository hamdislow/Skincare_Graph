import numpy as np
import pandas as pd
import pytest

from skincare_graph.features import (
    build_product_features,
    build_user_profiles,
    canonical_ingredient,
    split_ingredients,
)


@pytest.fixture
def products() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Product_ID": [1, 2, 3, 4, 5],
            "Brand": ["A", "A", "B", "B", "C"],
            "Price": [10, 20, 30, 40, 50],
            "Ingredients": [
                "Hyaluronic_Acid",
                "Salicylic_Acid",
                "Ceramides",
                "Retinol",
                "Vitamin_C",
            ],
        }
    )


@pytest.fixture
def users() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "User_ID": [10, 11, 12],
            "Skin_Type": ["Dry", "Oily", "Normal"],
            "Diet": ["Balanced", "High_Sugar", "Balanced"],
            "Hormonal_Status": ["Stable", "Pregnant", "Stable"],
            "Budget_Level": ["Low", "Medium", "High"],
            "Acne_Severity": [0.0, 8.0, 0.0],
            "Dryness_Severity": [10.0, 0.0, 0.0],
            "Pigmentation_Severity": [0.0, 0.0, 0.0],
            "Aging_Severity": [0.0, 0.0, 0.0],
            "Sensitivity_Severity": [0.0, 0.0, 0.0],
        }
    )


def test_split_ingredients_normalises_and_deduplicates():
    assert split_ingredients("Retinol | Hyaluronic_Acid|retinol") == [
        "retinol",
        "hyaluronic_acid",
    ]
    assert canonical_ingredient("  Vitamin C ") == "vitamin_c"
    assert split_ingredients(None) == []


def test_product_features_shape(products):
    features = build_product_features(products)

    assert features.product_ids.tolist() == [1, 2, 3, 4, 5]
    assert features.ingredient_matrix.shape == (5, 5)
    assert features.ingredient_matrix.sum() == 5
    assert np.allclose(features.price_norm.min(), 0.0)
    assert np.allclose(features.price_norm.max(), 1.0)


def test_content_similarity_is_symmetric_with_zero_diagonal(products):
    similarity = build_product_features(products).content_similarity

    assert np.allclose(similarity, similarity.T)
    assert np.allclose(np.diag(similarity), 0.0)


def test_pregnancy_blocks_retinol(products, users):
    features = build_product_features(products)
    profiles = build_user_profiles(users, features)
    retinol = features.ingredient_names.index("retinol")
    pregnant = profiles.id_to_index[11]

    assert profiles.blocked[pregnant, retinol]
    assert not profiles.blocked[profiles.id_to_index[10], retinol]


def test_dry_user_prefers_hydrating_ingredients(products, users):
    features = build_product_features(products)
    profiles = build_user_profiles(users, features)
    dry = profiles.id_to_index[10]
    hyaluronic = features.ingredient_names.index("hyaluronic_acid")
    ceramides = features.ingredient_names.index("ceramides")

    assert profiles.preference[dry, hyaluronic] > 0
    assert profiles.preference[dry, ceramides] > 0
