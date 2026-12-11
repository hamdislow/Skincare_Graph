import numpy as np
import pandas as pd
import pytest

from skincare_graph.features import build_product_features, build_user_profiles
from skincare_graph.models import (
    CBF,
    Hybrid,
    HybridPrior,
    ItemCF,
    Popularity,
    Scope,
    UserCF,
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
            "User_ID": [10, 11, 12, 13],
            "Skin_Type": ["Dry", "Oily", "Normal", "Normal"],
            "Diet": ["Balanced", "Balanced", "Balanced", "Balanced"],
            "Hormonal_Status": ["Stable", "Pregnant", "Stable", "Stable"],
            "Budget_Level": ["Low", "Medium", "High", "Low"],
            "Acne_Severity": [0.0, 0.0, 0.0, 0.0],
            "Dryness_Severity": [10.0, 0.0, 0.0, 0.0],
            "Pigmentation_Severity": [0.0, 0.0, 0.0, 0.0],
            "Aging_Severity": [0.0, 0.0, 0.0, 0.0],
            "Sensitivity_Severity": [0.0, 0.0, 0.0, 0.0],
        }
    )


@pytest.fixture
def train() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "User_ID": [10, 10, 11, 11, 12, 12],
            "Product_ID": [2, 3, 2, 3, 4, 5],
            "User_Rating": [5.0, 5.0, 4.0, 5.0, 3.0, 4.0],
        }
    )


@pytest.fixture
def prepared(users, products, train):
    features = build_product_features(products)
    profiles = build_user_profiles(users, features)
    scope = Scope.build(users, products, train, features, profiles)
    return features, profiles, scope


def test_scope_excludes_rated_products(prepared):
    _, _, scope = prepared
    user_10 = scope.user_position[10]

    assert scope.excluded[user_10, 1]  # produk 2 sudah dirating
    assert scope.excluded[user_10, 2]  # produk 3 sudah dirating


def test_top_k_never_returns_excluded_products(train, prepared):
    features, profiles, scope = prepared
    cbf = CBF(train, features, profiles, scope)

    recommended = cbf.top_k(10, k=5)

    assert 2 not in recommended
    assert 3 not in recommended
    assert len(recommended) <= 5


def test_cbf_blocks_retinol_for_pregnant_user(train, prepared):
    features, profiles, scope = prepared
    cbf = CBF(train, features, profiles, scope)

    recommended = cbf.top_k(11, k=5)

    assert 4 not in recommended  # produk 4 mengandung retinol


def test_cbf_recommends_hydrating_product_for_dry_user(train, prepared):
    features, profiles, scope = prepared
    cbf = CBF(train, features, profiles, scope)

    assert cbf.top_k(10, k=1)[0] in {1, 3}


def test_popularity_prefers_highest_rated_product(train, prepared):
    _, _, scope = prepared
    popularity = Popularity(train, scope)

    # User 13 belum punya rating, sehingga produk 2 dan 3 masih boleh muncul.
    assert popularity.top_k(13, k=1)[0] == 3  # rata-rata rating tertinggi (5.0)


def test_hybrid_scores_stay_in_range(train, prepared):
    features, profiles, scope = prepared
    cbf = CBF(train, features, profiles, scope)
    item_cf = ItemCF(train, scope)
    hybrid = Hybrid(cbf, item_cf, beta=0.3)

    scores = hybrid.score(13)
    finite = scores[np.isfinite(scores)]

    assert finite.size > 0
    assert finite.max() <= 1.0 + 1e-6
    assert finite.min() >= 0.0
    assert len(hybrid.top_k(13, k=3)) <= 3


def test_hybrid_prior_uses_quality_vector(train, prepared):
    features, profiles, scope = prepared
    cbf = CBF(train, features, profiles, scope)
    item_cf = ItemCF(train, scope)
    popularity = Popularity(train, scope)
    model = HybridPrior(cbf, item_cf, popularity.quality, gamma=0.5, beta=0.3)

    assert model.gamma == 0.5
    assert len(model.top_k(13, k=3)) > 0


def test_user_cf_handles_user_without_ratings(train, prepared):
    _, _, scope = prepared
    user_cf = UserCF(train, scope)

    # User 13 tidak punya rating: model harus jatuh ke popularitas, bukan error.
    assert len(user_cf.top_k(13, k=3)) > 0
