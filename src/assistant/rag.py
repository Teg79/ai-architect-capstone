from typing import List, Dict, Any
import httpx

from .config import settings
from .embeddings import EmbeddingClient
from .vectorstore import VectorStore


def build_context(docs: List[Dict[str, Any]]) -> str:
    parts: List[str] = []
    for i, d in enumerate(docs, 1):
        parts.append(f"[Source {i}] {d.get('source','')}\n{d.get('text','')}\n")
    return "\n".join(parts)


def answer_question(question: str, store: VectorStore, top_k: int | None = None) -> Dict[str, Any]:
    top_k = top_k or settings.top_k
    embedder = EmbeddingClient()
    q_emb = embedder.embed([question])[0]
    results = store.search(q_emb, top_k)

    context_docs: List[Dict[str, Any]] = []
    for score, meta in results:
        context_docs.append({
            "text": meta.get("text", ""),
            "source": meta.get("source", ""),
            "score": score,
        })

    prompt_context = build_context(context_docs)
    system_prompt = (
        "You are a helpful educational assistant. Use only the provided sources to answer. "
        "If the answer is not in the sources, say you don't know. Provide citations like [Source N]."
    )
    user_prompt = f"Question: {question}\n\nSources:\n{prompt_context}"

    url = f"{settings.ollama_base_url}/api/chat"
    payload = {
        "model": settings.ollama_llm_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
    }
    with httpx.Client(timeout=120) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = data.get("message", {}).get("content") or data.get("choices", [{}])[0].get("message", {}).get("content", "")

    return {
        "answer": content,
        "sources": context_docs,
    }
