from skincare_graph.config import Neo4jConfig

ENV_KEYS = ("NEO4J_URI", "NEO4J_USER", "NEO4J_PASSWORD", "NEO4J_DATABASE")


def test_config_uses_defaults_when_env_is_empty(monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)

    config = Neo4jConfig.from_env()

    assert config.uri == "bolt://localhost:7687"
    assert config.user == "neo4j"
    assert config.database == "neo4j"


def test_config_reads_environment(monkeypatch):
    monkeypatch.setenv("NEO4J_URI", "bolt://neo4j:7687")
    monkeypatch.setenv("NEO4J_USER", "test-user")
    monkeypatch.setenv("NEO4J_PASSWORD", "test-password")
    monkeypatch.setenv("NEO4J_DATABASE", "test-db")

    config = Neo4jConfig.from_env()

    assert config.uri == "bolt://neo4j:7687"
    assert config.user == "test-user"
    assert config.password == "test-password"
    assert config.database == "test-db"
