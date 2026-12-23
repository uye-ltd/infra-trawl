.PHONY: build up down logs status test lint smoke

COMPOSE = docker compose -f docker/docker-compose.yml

# Local development only: the server installs signed images from CI.
build:
	$(COMPOSE) build --pull

up:
	$(COMPOSE) up -d --wait

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

status:
	$(COMPOSE) ps

test: lint smoke

lint:
	tests/lint.sh

smoke: build
	tests/smoke.sh
