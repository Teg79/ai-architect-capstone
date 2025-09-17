# Personalized Educational Assistant (RAG over Google Drive)

An AI-powered RAG assistant that ingests documents from Google Drive (docs, slides, PDFs, PPTX, DOCX, TXT), builds and updates a FAISS vector database, and answers questions using a locally running Ollama LLM (`gpt-oss`).

## Troubleshooting
- Embeddings error: `Invalid embedding response from Ollama` or similar
  - Ensure Ollama is running and models are pulled:
    ```bash
    ollama serve &
    ollama pull nomic-embed-text
    ollama pull gpt-oss
    ```
  - If using Docker compose, pull models in the container:
    ```bash
    docker exec -it ollama ollama pull nomic-embed-text
    docker exec -it ollama ollama pull gpt-oss
    ```
  - Verify the embeddings endpoint manually (optional):
    ```bash
    curl -s http://localhost:11434/api/embeddings -X POST \
      -d '{"model":"nomic-embed-text","input":"hello"}' | jq
    ```
  - Set `OLLAMA_BASE_URL` and `OLLAMA_EMBED_MODEL` in `.env` if needed.

## Upload files to Google Drive (optional helper)
Use the provided script to upload a local file or directory to a specific Drive folder (requires write scope on first run).

```bash
# Create/activate venv and install deps first (see Setup)
python scripts/upload_to_drive.py --folder-id <FOLDER_ID> --path path/to/file_or_dir
```
- The script reuses `config/credentials/credentials.json` and stores a separate `token_upload.json` in the same folder.
- You can also use the Makefile shortcut:
```bash
make upload FOLDER_ID=<FOLDER_ID> PATH=path/to/file_or_dir
```

## Google Drive API Credentials (credentials.json)
Follow these steps to enable the API, create OAuth credentials, and place the file in the project.

1) Enable the API
- Open `https://console.cloud.google.com/` and select (or create) a project.
- Go to “APIs & Services” → “Library”.
- Search “Google Drive API” → “Enable”.

2) Configure OAuth consent screen
- “APIs & Services” → “OAuth consent screen”.
- Choose “External” (or “Internal” for Workspace) and fill required fields.
- If status is “Testing”, add your Google account under “Test users”.

3) Create OAuth client credentials
- “APIs & Services” → “Credentials” → “Create Credentials” → “OAuth client ID”.
- Application type: “Desktop app”.
- Name it and create → Download the JSON.

4) Place the file
- Save the downloaded JSON as `config/credentials/credentials.json` in this repo.
- On first auth, the app opens a browser; after completing the flow, it writes `config/credentials/token.json`.

5) Configure environment
- Ensure `.env` contains (defaults already set):
```
CREDENTIALS_DIR=config/credentials
```
- Set your Drive folders (comma-separated IDs):
```
GOOGLE_DRIVE_FOLDER_IDS=folderId1,folderId2
```

6) Test the authentication
- Using CLI (drive-only sync):
```bash
python -m src.assistant.cli ingest --drive-only
```
- Using Streamlit UI: open the UI, enable “Drive only” and click “Run Ingestion”.

Notes
- The app uses read-only scope: `https://www.googleapis.com/auth/drive.readonly`.
- You can find a folder ID from the URL: `https://drive.google.com/drive/folders/<FOLDER_ID>`.

## Streamlit UI
### Local
```bash
# Ensure dependencies are installed and Ollama is running
streamlit run streamlit_app.py
```
- Sidebar options: Use sample dataset, Drive only, Ignore parse cache, Rebuild index.
- Buttons: Run Ingestion, Ask.
- The UI interacts directly with the same codebase (`cli.ingest`, `rag.answer_question`).

### Docker (via docker-compose)
```bash
docker compose up -d --build
# Pull models inside Ollama once
docker exec -it ollama ollama pull gpt-oss
docker exec -it ollama ollama pull nomic-embed-text
```
- UI available at `http://localhost:8501`.
- API still available at `http://localhost:8000`.

## Features
- Google Drive synchronization for specified folders
- Parsing for PDF, DOCX, PPTX, TXT, and exported Google Docs/Slides
- Text chunking and FAISS vector store with persistence
- Embeddings via Ollama (default: `nomic-embed-text`)
- RAG pipeline using Ollama `gpt-oss`
- CLI: ingest, ask, schedule
- Optional FastAPI API `/ask`
- Scheduler (APScheduler) for periodic ingestion
- Sample healthcare dataset for quick start

## CLI Usage
```bash
# Ingest (sync from Drive and rebuild/update index incrementally)
python -m src.assistant.cli ingest

# Ingest sample dataset (no Google Drive needed)
python -m src.assistant.cli ingest --sample

# Force Google Drive sync only (skip local sample even if present)
python -m src.assistant.cli ingest --drive-only

# Ignore parsed cache and force re-parse all files
python -m src.assistant.cli ingest --no-cache

# Rebuild vector index from scratch (discard current index before adding new chunks)
python -m src.assistant.cli ingest --force

# Combine options (e.g., drive-only + no-cache + force)
python -m src.assistant.cli ingest --drive-only --no-cache --force

# Ask a question
python -m src.assistant.cli ask "What are the main topics of lecture 2?"

# Schedule ingestion every N minutes
python -m src.assistant.cli schedule --minutes 60
```

## Architecture
- `src/assistant/drive_sync.py`: Sync files from Drive to `data/raw` and track state
- `src/assistant/parsers/*`: Extract text from files
- `src/assistant/chunking.py`: Split text into chunks
- `src/assistant/embeddings.py`: Get embeddings from Ollama
- `src/assistant/vectorstore.py`: FAISS store load/save/search
- `src/assistant/rag.py`: Retrieval + prompting to answer
- `src/assistant/cli.py`: Typer CLI
- `src/assistant/api.py`: FastAPI service
- `src/assistant/scheduler.py`: APScheduler job

## Requirements
- Python 3.10+
- Ollama installed and running locally
  - Install: see `https://ollama.com`
  - Pull models: `ollama pull gpt-oss`, `ollama pull nomic-embed-text`
- Google Cloud project with Drive API enabled

## Setup (Local)
1. Create and activate a virtual env, then install dependencies:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
2. Configure environment variables:
- Copy `.env.example` to `.env` and edit values.
- Place Google credentials files:
  - `credentials.json` (OAuth client) in `config/credentials/`
  - `token.json` will be generated at first auth.

3. Start Ollama server locally:
```bash
ollama serve &
ollama pull gpt-oss
ollama pull nomic-embed-text
```

## Sample Dataset (Healthcare)
- Location: `data/sample/` includes `clinical_guidelines.txt`, `lecture_transcript.txt`, `case_study.txt`.
- Ingest the sample dataset (no Google Drive required):
```bash
python -m src.assistant.cli ingest --sample
```

## Docker
### docker-compose
1. Ensure Docker is installed and running.
2. Build and start services:
```bash
docker compose up -d --build
```
3. Pull models inside Ollama container (first run only):
```bash
docker exec -it ollama ollama pull gpt-oss
docker exec -it ollama ollama pull nomic-embed-text
```
4. Ingest sample data inside app container:
```bash
docker exec -it educational-assistant python -m src.assistant.cli ingest --sample
```
5. Use API at `http://localhost:8000/ask`.

## API Usage
```bash
uvicorn src.assistant.api:app --reload
# Then POST {"question": "..."} to /ask
```

## Testing
- Run the full test suite:
```bash
pytest
```
- Tests mock calls to Ollama via `httpx.Client` to avoid external dependencies.
- See `tests/test_embeddings.py` and `tests/test_rag.py` for examples on monkeypatching `httpx.Client` and injecting stub stores.

## Data Model & Persistence
- `data/raw`: Downloaded source files
- `data/parsed`: Extracted text cache per file
- `data/index`: FAISS index files + docstore metadata
- `config/state.json`: Drive sync state (fileId -> md5, modifiedTime)

## Supported File Types
- Google Docs/Slides (exported to PDF/Text slides)
- PDF, DOCX, PPTX, TXT

## Scheduling
- Uses APScheduler; default Timezone is system time.
- Alternatively set a cron job:
```bash
*/30 * * * * cd /path/to/repo && . .venv/bin/activate && python -m src.assistant.cli ingest >> ingest.log 2>&1
```

## Development
- Code is typed and structured for clarity.

## License
MIT
