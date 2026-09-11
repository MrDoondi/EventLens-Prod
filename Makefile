.PHONY: up down logs build api-shell web-shell migrate test health e2e up-prod down-prod

up:
	docker compose up -d --build

# Image-only API/web/worker (no bind mounts / no --reload). Still uses local Postgres/Redis/Qdrant/MinIO.
up-prod:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build

down:
	docker compose down

down-prod:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml down

logs:
	docker compose logs -f

build:
	docker compose build

api-shell:
	docker compose exec api sh

web-shell:
	docker compose exec web sh

migrate:
	docker compose exec api alembic upgrade head

test:
	docker compose exec -e APP_ENV=test -e FACE_DETECTION_PROVIDER=hash -e FACE_WARMUP_ON_STARTUP=false api pytest -q

health:
	curl -sf http://localhost:8000/health && echo && curl -sf http://localhost:8000/ready && echo

e2e:
	bash scripts/e2e.sh
