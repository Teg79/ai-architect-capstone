import os
import shutil
from src.assistant.vectorstore import VectorStore


def setup_module(module):
    if os.path.exists("/Volumes/Dev/AI-Arch/capstone/tmp_index"):
        shutil.rmtree("/Volumes/Dev/AI-Arch/capstone/tmp_index")


def test_add_and_search():
    vs = VectorStore("/Volumes/Dev/AI-Arch/capstone/tmp_index")
    vs.load()
    embeddings = [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ]
    metas = [
        {"text": "alpha", "source": "a"},
        {"text": "beta", "source": "b"},
        {"text": "gamma", "source": "c"},
    ]
    vs.add(embeddings, metas)
    vs.save()

    vs2 = VectorStore("/Volumes/Dev/AI-Arch/capstone/tmp_index")
    vs2.load()
    res = vs2.search([1.0, 0.0, 0.0], top_k=2)
    assert len(res) == 2
    # first should be alpha (highest cosine similarity)
    assert res[0][1]["text"] == "alpha"
