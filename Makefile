.PHONY: init up down restart logs ps shell neo4j-shell test clean \
        remote-init remote-up remote-down remote-logs tunnel \
        server-init server-up server-down server-logs backup

REMOTE_ENV ?= .env.remote
SERVER_ENV ?= .env.server
REMOTE_COMPOSE = docker compose --env-file $(REMOTE_ENV) -f docker-compose.remote.yml
SERVER_COMPOSE = docker compose --env-file $(SERVER_ENV) -f deploy/docker-compose.server.yml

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

remote-init:
	@test -f $(REMOTE_ENV) || cp .env.remote.example $(REMOTE_ENV)
	@echo "Edit $(REMOTE_ENV), lalu jalankan: make remote-up"

remote-up:
	@test -f $(REMOTE_ENV) || (echo "Buat $(REMOTE_ENV) dulu: make remote-init" && exit 1)
	$(REMOTE_COMPOSE) up -d --build

remote-down:
	$(REMOTE_COMPOSE) down

remote-logs:
	$(REMOTE_COMPOSE) logs -f

tunnel:
	./scripts/ssh_tunnel.sh $(HOST)

server-init:
	@test -f $(SERVER_ENV) || cp .env.server.example $(SERVER_ENV)
	@echo "Edit $(SERVER_ENV) sebelum menjalankan: make server-up"

server-up:
	@test -f $(SERVER_ENV) || (echo "Buat $(SERVER_ENV) dulu: make server-init" && exit 1)
	$(SERVER_COMPOSE) up -d

server-down:
	$(SERVER_COMPOSE) down

server-logs:
	$(SERVER_COMPOSE) logs -f

backup:
	./scripts/backup_neo4j.sh
