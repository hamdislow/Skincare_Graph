.PHONY: init up down restart logs ps shell neo4j-shell test clean

init:
	@test -f .env || cp .env.example .env
	docker compose build

up:
	docker compose up -d

down:
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f

ps:
	docker compose ps

shell:
	docker compose exec jupyter bash

neo4j-shell:
	@docker compose exec neo4j sh -lc 'cypher-shell -a bolt://localhost:7687 -u "$${NEO4J_AUTH%%/*}" -p "$${NEO4J_AUTH#*/}"'

test:
	docker compose exec jupyter pytest -q

clean:
	docker compose down -v
