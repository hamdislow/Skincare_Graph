"""Helper koneksi ke Neo4j."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from neo4j import Driver, GraphDatabase, Session

from .config import Neo4jConfig, get_neo4j_config


def create_driver(config: Neo4jConfig | None = None) -> Driver:
    """Buat driver Neo4j dari konfigurasi environment."""

    config = config or get_neo4j_config()
    return GraphDatabase.driver(config.uri, auth=(config.user, config.password))


@contextmanager
def neo4j_session(config: Neo4jConfig | None = None) -> Iterator[Session]:
    """Context manager session Neo4j yang selalu menutup driver."""

    config = config or get_neo4j_config()
    driver = create_driver(config)
    try:
        with driver.session(database=config.database) as session:
            yield session
    finally:
        driver.close()


def verify_connection(config: Neo4jConfig | None = None) -> None:
    """Pastikan server Neo4j dapat dihubungi."""

    config = config or get_neo4j_config()
    driver = create_driver(config)
    try:
        driver.verify_connectivity()
    finally:
        driver.close()
