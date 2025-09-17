import os
from pydantic import BaseModel
from dotenv import load_dotenv
from typing import List

load_dotenv()


class Settings(BaseModel):
    google_drive_folder_ids: List[str] = []
    data_dir: str = os.getenv("DATA_DIR", "data")
    index_dir: str = os.getenv("INDEX_DIR", "data/index")
    raw_dir: str = os.getenv("RAW_DIR", "data/raw")
    parsed_dir: str = os.getenv("PARSED_DIR", "data/parsed")
    state_path: str = os.getenv("STATE_PATH", "config/state.json")
    credentials_dir: str = os.getenv("CREDENTIALS_DIR", "config/credentials")

    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_llm_model: str = os.getenv("OLLAMA_LLM_MODEL", "gpt-oss")
    ollama_embed_model: str = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

    chunk_size: int = int(os.getenv("CHUNK_SIZE", "1000"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "200"))
    top_k: int = int(os.getenv("TOP_K", "6"))

    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))

    @classmethod
    def load(cls) -> "Settings":
        folder_ids = os.getenv("GOOGLE_DRIVE_FOLDER_IDS", "").strip()
        ids = [f.strip() for f in folder_ids.split(",") if f.strip()]
        return cls(google_drive_folder_ids=ids)


settings = Settings.load()
