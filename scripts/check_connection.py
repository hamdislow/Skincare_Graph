"""Cek koneksi Neo4j dan tampilkan versi server serta GDS."""

from neo4j.exceptions import Neo4jError

from skincare_graph.config import get_neo4j_config
from skincare_graph.db import neo4j_session


def main() -> None:
    config = get_neo4j_config()
    print(f"Menghubungkan ke {config.uri} (database: {config.database}) ...")

    with neo4j_session(config) as session:
        server = session.run(
            "CALL dbms.components() "
            "YIELD name, versions, edition "
            "RETURN name, versions[0] AS version, edition"
        ).single()

        if server:
            print(f"Neo4j : {server['name']} {server['version']} ({server['edition']})")

        try:
            gds = session.run(
                "CALL gds.version() YIELD gdsVersion RETURN gdsVersion"
            ).single()
            if gds:
                print(f"GDS   : {gds['gdsVersion']}")
        except Neo4jError as exc:
            print(f"GDS   : tidak tersedia ({exc.code})")

    print("Koneksi berhasil.")


if __name__ == "__main__":
    main()
