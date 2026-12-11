import pandas as pd
import pytest

from skincare_graph import data


def make_frames():
    users = pd.DataFrame({"User_ID": [1, 2, 3]})
    products = pd.DataFrame({"Product_ID": [10, 11, 12]})
    interactions = pd.DataFrame(
        {
            "User_ID": [1, 1, 2, 2, 3, 3],
            "Product_ID": [10, 11, 10, 12, 11, 12],
            "User_Rating": [5, 4, 3, 4, 5, 2],
        }
    )
    return users, products, interactions


def test_validate_accepts_consistent_data():
    users, products, interactions = make_frames()
    data.validate(users, products, interactions)


def test_validate_rejects_duplicate_interaction():
    users, products, interactions = make_frames()
    interactions = pd.concat([interactions, interactions.iloc[[0]]], ignore_index=True)

    with pytest.raises(ValueError, match="duplikat"):
        data.validate(users, products, interactions)


def test_validate_rejects_unknown_product():
    users, products, interactions = make_frames()
    interactions.loc[0, "Product_ID"] = 999

    with pytest.raises(ValueError, match="Product_ID"):
        data.validate(users, products, interactions)


def test_split_leave_one_out_moves_one_row_per_user():
    _, _, interactions = make_frames()
    train, test = data.split_leave_one_out(interactions, seed=42)

    assert len(test) == interactions["User_ID"].nunique()
    assert len(train) + len(test) == len(interactions)
    assert test.groupby("User_ID").size().eq(1).all()
    assert not train.duplicated(subset=["User_ID", "Product_ID"]).any()
    assert not test.duplicated(subset=["User_ID", "Product_ID"]).any()
