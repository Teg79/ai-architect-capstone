import os
import json
from typing import List, Dict, Any, Tuple
import numpy as np
import faiss


class VectorStore:
    def __init__(self, index_dir: str):
        self.index_dir = index_dir
        os.makedirs(self.index_dir, exist_ok=True)
        self.index_path = os.path.join(self.index_dir, "index.faiss")
        self.meta_path = os.path.join(self.index_dir, "store.jsonl")
        self.dim_path = os.path.join(self.index_dir, "dim.json")
        self.index: faiss.Index | None = None
        self.metadatas: List[Dict[str, Any]] = []

    def _load_dim(self) -> int | None:
        if not os.path.exists(self.dim_path):
            return None
        with open(self.dim_path, "r", encoding="utf-8") as f:
            return json.load(f).get("dim")

    def _save_dim(self, dim: int) -> None:
        with open(self.dim_path, "w", encoding="utf-8") as f:
            json.dump({"dim": dim}, f)

    def load(self) -> None:
        dim = self._load_dim()
        if os.path.exists(self.index_path) and dim is not None:
            self.index = faiss.read_index(self.index_path)
            self.metadatas = []
            if os.path.exists(self.meta_path):
                with open(self.meta_path, "r", encoding="utf-8") as f:
                    for line in f:
                        self.metadatas.append(json.loads(line))
        else:
            self.index = None
            self.metadatas = []

    def _ensure_index(self, dim: int) -> None:
        if self.index is None:
            self.index = faiss.IndexFlatIP(dim)
            self._save_dim(dim)

    def save(self) -> None:
        if self.index is not None:
            faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, "w", encoding="utf-8") as f:
            for m in self.metadatas:
                f.write(json.dumps(m, ensure_ascii=False) + "\n")

    def add(self, embeddings: List[List[float]], metadatas: List[Dict[str, Any]]) -> None:
        if not embeddings:
            return
        vecs = np.array(embeddings, dtype="float32")
        norms = np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-10
        vecs = vecs / norms
        dim = vecs.shape[1]
        self._ensure_index(dim)
        self.index.add(vecs)
        self.metadatas.extend(metadatas)

    def search(self, query_embedding: List[float], top_k: int) -> List[Tuple[float, Dict[str, Any]]]:
        if self.index is None or self.index.ntotal == 0:
            return []
        q = np.array([query_embedding], dtype="float32")
        q = q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-10)
        scores, idxs = self.index.search(q, top_k)
        results: List[Tuple[float, Dict[str, Any]]] = []
        for score, idx in zip(scores[0], idxs[0]):
            if idx < 0:
                continue
            meta = self.metadatas[idx]
            results.append((float(score), meta))
        return results
