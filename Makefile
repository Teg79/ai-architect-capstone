SHELL := /bin/bash
VENV := .venv
PY := python
UVICORN := uvicorn
STREAMLIT := streamlit

# Default variables (override on command line)
QUESTION ?= What are the main topics of lecture 2?
INGEST_ARGS ?=

.PHONY: setup test ingest ingest-sample ingest-drive ingest-rebuild ask api ui docker-up docker-down docker-logs docker-pull-models

setup:
	@if [ ! -d $(VENV) ]; then $(PY) -m venv $(VENV); fi
	@. $(VENV)/bin/activate && pip install -r requirements.txt

test:
	@. $(VENV)/bin/activate && pytest

ingest:
	@. $(VENV)/bin/activate && $(PY) -m src.assistant.cli ingest $(INGEST_ARGS)

ingest-sample:
	@$(MAKE) ingest INGEST_ARGS="--sample"

ingest-drive:
	@$(MAKE) ingest INGEST_ARGS="--drive-only"

ingest-rebuild:
	@$(MAKE) ingest INGEST_ARGS="--no-cache --force"

ask:
	@. $(VENV)/bin/activate && $(PY) -m src.assistant.cli ask "$(QUESTION)"

api:
	@. $(VENV)/bin/activate && $(UVICORN) src.assistant.api:app --host 0.0.0.0 --port 8000

ui:
	@. $(VENV)/bin/activate && $(STREAMLIT) run streamlit_app.py

# Docker helpers

docker-up:
	@docker compose up -d --build

docker-down:
	@docker compose down

docker-logs:
	@docker compose logs -f --tail=200

docker-pull-models:
	@docker exec -it ollama ollama pull gpt-oss || true
	@docker exec -it ollama ollama pull nomic-embed-text || true

upload:
	@. $(VENV)/bin/activate && $(PY) scripts/upload_to_drive.py --folder-id "$(FOLDER_ID)" --path "$(PATH)"
