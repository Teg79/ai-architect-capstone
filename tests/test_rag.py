from src.assistant.rag import answer_question
from src.assistant.embeddings import EmbeddingClient


class _StubStore:
    def __init__(self, results):
        self._results = results

    def search(self, query_embedding, top_k):
        return self._results[:top_k]


class _MockResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class _MockClient:
    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def post(self, url, json):
        return _MockResponse({
            "message": {"content": "This is an answer with citations [Source 1]."}
        })


def test_answer_question(monkeypatch):
    import httpx

    # Mock embedding to stable value
    def _fake_embed(self, texts):
        return [[0.1, 0.2, 0.3] for _ in texts]

    monkeypatch.setattr(EmbeddingClient, "embed", _fake_embed)
    monkeypatch.setattr(httpx, "Client", _MockClient)

    store = _StubStore([
        (0.99, {"text": "alpha text", "source": "alpha"}),
        (0.88, {"text": "beta text", "source": "beta"}),
    ])

    out = answer_question("What is alpha?", store, top_k=2)
    assert "answer" in out and "sources" in out
    assert "[Source 1]" in out["answer"]
    assert out["sources"][0]["source"] == "alpha"
