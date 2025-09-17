FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV DATA_DIR=/app/data \
    INDEX_DIR=/app/data/index \
    RAW_DIR=/app/data/raw \
    PARSED_DIR=/app/data/parsed \
    STATE_PATH=/app/config/state.json \
    CREDENTIALS_DIR=/app/config/credentials \
    OLLAMA_BASE_URL=http://ollama:11434 \
    OLLAMA_LLM_MODEL=gpt-oss \
    OLLAMA_EMBED_MODEL=nomic-embed-text

EXPOSE 8000

CMD ["uvicorn", "src.assistant.api:app", "--host", "0.0.0.0", "--port", "8000"]
