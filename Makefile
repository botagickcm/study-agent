.PHONY: up down moodle-sync lint test

COMPOSE = docker compose -f deploy/docker-compose.yml

up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

moodle-sync:
	go run ./cmd/moodle-sync

lint:
	golangci-lint run ./...

test:
	go test ./...
