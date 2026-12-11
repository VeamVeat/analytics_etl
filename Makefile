.PHONY: up down logs status test

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

status:
	docker compose ps

test:
	PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
