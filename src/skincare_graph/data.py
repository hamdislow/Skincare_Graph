"""Membaca dataset dan membagi interaksi untuk evaluasi.

Tiga file CSV yang dipakai:

- ``users.csv``       : profil pengguna
- ``products.csv``    : katalog produk
- ``interactions.csv``: rating pengguna terhadap produk
"""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

USERS_CSV = RAW_DIR / "users.csv"
PRODUCTS_CSV = RAW_DIR / "products.csv"
INTERACTIONS_CSV = RAW_DIR / "interactions.csv"


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Muat ketiga dataset lalu validasi.

    Mengembalikan ``(users, products, interactions)``.
    """

    users = pd.read_csv(USERS_CSV)
    products = pd.read_csv(PRODUCTS_CSV)
    interactions = pd.read_csv(INTERACTIONS_CSV)
    validate(users, products, interactions)
    return users, products, interactions


def validate(
    users: pd.DataFrame,
    products: pd.DataFrame,
    interactions: pd.DataFrame,
) -> None:
    """Pastikan data konsisten. Melempar ``ValueError`` bila ada masalah."""

    problems: list[str] = []

    if users["User_ID"].duplicated().any():
        problems.append("User_ID duplikat pada users.csv")
    if products["Product_ID"].duplicated().any():
        problems.append("Product_ID duplikat pada products.csv")
    if interactions.duplicated(subset=["User_ID", "Product_ID"]).any():
        problems.append("Pasangan User_ID-Product_ID duplikat pada interactions.csv")
    if not interactions["User_Rating"].between(0, 5).all():
        problems.append("User_Rating harus berada di antara 0 dan 5")
    if not set(interactions["User_ID"]) <= set(users["User_ID"]):
        problems.append("Ada User_ID pada interactions.csv yang tidak ada di users.csv")
    if not set(interactions["Product_ID"]) <= set(products["Product_ID"]):
        problems.append("Ada Product_ID pada interactions.csv yang tidak ada di products.csv")

    if problems:
        raise ValueError("Dataset tidak valid:\n- " + "\n- ".join(problems))


def split_leave_one_out(
    interactions: pd.DataFrame,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ambil satu rating acak per pengguna sebagai data uji.

    Sisanya menjadi data latih. Setiap pengguna pada dataset ini punya lima
    rating, sehingga data latih berisi empat rating per pengguna.
    """

    test = interactions.groupby("User_ID", group_keys=False).sample(
        n=1, random_state=seed
    )
    train = interactions.drop(test.index).reset_index(drop=True)
    return train, test.reset_index(drop=True)
