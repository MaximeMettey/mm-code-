# Makefile pour Code LLM

.PHONY: help install dev-install test lint format clean run docker-build docker-run

help:
	@echo "Commandes disponibles:"
	@echo "  make install      - Installer les dépendances"
	@echo "  make dev-install  - Installer les dépendances de dev"
	@echo "  make test         - Lancer les tests"
	@echo "  make lint         - Vérifier le code"
	@echo "  make format       - Formater le code"
	@echo "  make clean        - Nettoyer les fichiers temporaires"
	@echo "  make run          - Démarrer le serveur"
	@echo "  make docker-build - Build l'image Docker"
	@echo "  make docker-run   - Lancer avec Docker"

install:
	pip install -r requirements.txt

dev-install: install
	pip install pytest pytest-asyncio black ruff

test:
	pytest tests/ -v

lint:
	ruff check src/ tests/
	black --check src/ tests/

format:
	black src/ tests/ examples/
	ruff check --fix src/ tests/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov
	rm -rf dist build

run:
	python start_server.py

docker-build:
	docker build -t code-llm:latest .

docker-run:
	docker run -p 8000:8000 code-llm:latest
