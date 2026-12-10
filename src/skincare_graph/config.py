"""Konfigurasi project yang dibaca dari environment variable."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Neo4jConfig:
    """Parameter koneksi Neo4j."""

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


def get_neo4j_config() -> Neo4jConfig:
    """Ambil konfigurasi Neo4j dari environment saat ini."""

    return Neo4jConfig.from_env()
