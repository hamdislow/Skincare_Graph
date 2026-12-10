"""Lokasi folder data yang dipakai bersama oleh notebook dan script."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

INTERACTIONS_CSV = RAW_DATA_DIR / "interactions.csv"
