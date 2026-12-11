.PHONY: up down reset train seed test-backend test-frontend

up:
	docker compose up --build

down:
	docker compose down

reset:
	docker compose down -v

train:
	python scripts/train_model.py

seed:
	python scripts/seed_database.py

test-backend:
	cd backend && pytest -v

test-frontend:
	cd frontend && npm test

