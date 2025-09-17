import types
from src.assistant.embeddings import EmbeddingClient


class _MockResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class _MockClient:
    def __init__(self, *args, **kwargs):
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def post(self, url, json):
        self.calls.append((url, json))
        idx = len(self.calls) - 1
        # return a vector [idx, idx+1]
        return _MockResponse({"embedding": [float(idx), float(idx + 1)]})


def test_embed_batches(monkeypatch):
    import httpx
    monkeypatch.setattr(httpx, "Client", _MockClient)

    client = EmbeddingClient(base_url="http://mock", model="mock-embed")
    texts = ["a", "b", "c"]
    vecs = client.embed(texts)
    assert len(vecs) == 3
    assert vecs[0] == [0.0, 1.0]
    assert vecs[2] == [2.0, 3.0]
