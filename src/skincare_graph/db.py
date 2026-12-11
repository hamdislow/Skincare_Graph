"""Koneksi Neo4j: konfigurasi, driver, dan helper query.

Dipakai oleh notebook 02/04 dan ``scripts/check_connection.py``.
"""

import os
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Neo4jConfig:
    """Parameter koneksi Neo4j yang dibaca dari environment."""

    uri: str
    user: str
    password: str
    database: str

    @classmethod
    def from_env(cls) -> "Neo4jConfig":
        return cls(
            uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            user=os.getenv("NEO4J_USER", "neo4j"),
            password=os.getenv("NEO4J_PASSWORD", "skincare-graph-dev"),
            database=os.getenv("NEO4J_DATABASE", "neo4j"),
        )


def create_driver(config: Neo4jConfig | None = None):
    """Buat driver Neo4j."""

    from neo4j import GraphDatabase

    config = config or Neo4jConfig.from_env()
    return GraphDatabase.driver(config.uri, auth=(config.user, config.password))


@contextmanager
def session(config: Neo4jConfig | None = None) -> Iterator:
    """Context manager session Neo4j; driver selalu ditutup."""

    config = config or Neo4jConfig.from_env()
    driver = create_driver(config)
    try:
        with driver.session(database=config.database) as neo4j_session:
            yield neo4j_session
    finally:
        driver.close()


def run(query: str, **params) -> list[dict]:
    """Jalankan satu query Cypher dan kembalikan hasilnya sebagai list of dict."""

    with session() as neo4j_session:
        result = neo4j_session.run(query, **params)
        return [record.data() for record in result]


def verify_connection(config: Neo4jConfig | None = None) -> None:
    """Pastikan server Neo4j dapat dihubungi."""

    driver = create_driver(config)
    try:
        driver.verify_connectivity()
    finally:
        driver.close()


def run_cypher_file(path: str | Path) -> int:
    """Jalankan file ``.cypher`` (perintah dipisahkan titik koma).

    Baris komentar ``//`` dan baris kosong dilewati. Mengembalikan jumlah
    perintah yang dieksekusi.
    """

    statements: list[str] = []
    buffer: list[str] = []

    for line in Path(path).read_text().splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        buffer.append(line)
        if stripped.endswith(";"):
            statements.append("\n".join(buffer).rstrip(";"))
            buffer = []

    if buffer:
        statements.append("\n".join(buffer))

    with session() as neo4j_session:
        for statement in statements:
            neo4j_session.run(statement).consume()

    return len(statements)
