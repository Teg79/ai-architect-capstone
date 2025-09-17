import httpx
from typing import List
from .config import settings


class EmbeddingClient:
    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = base_url or settings.ollama_base_url
        self.model = model or settings.ollama_embed_model

    def embed(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        url = f"{self.base_url}/api/embeddings"
        vectors: List[List[float]] = []
        try:
            with httpx.Client(timeout=120) as client:
                for t in texts:
                    # Some Ollama versions expect 'prompt' (not 'input') for embeddings
                    payload = {"model": self.model, "prompt": t}
                    resp = client.post(url, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    vec = None
                    if isinstance(data, dict):
                        vec = data.get("embedding")
                        if not vec and isinstance(data.get("data"), list) and data["data"]:
                            vec = data["data"][0].get("embedding")
                    if not vec:
                        raise RuntimeError(
                            "Embedding not returned by Ollama. Ensure the embeddings model is installed and server is running.\n"
                            f"Tried model: '{self.model}' at {self.base_url}.\n"
                            "Run: 'ollama serve &' then 'ollama pull nomic-embed-text' (or set OLLAMA_EMBED_MODEL)."
                        )
                    vectors.append(vec)
        except httpx.HTTPError as e:
            raise RuntimeError(
                f"Failed to call Ollama embeddings API at {url}: {e}.\n"
                "Make sure Ollama is running (ollama serve) and reachable, and the model is pulled."
            ) from e
        return vectors
