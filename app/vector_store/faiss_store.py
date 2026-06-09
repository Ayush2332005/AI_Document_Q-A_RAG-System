"""app/vector_store/faiss_store.py — Per-user FAISS index with bug fixes."""
from __future__ import annotations
import json
import logging
from typing import Dict, List, Tuple
from uuid import UUID
import numpy as np
from app.core.config import settings

logger = logging.getLogger(__name__)


class UserFAISSIndex:
    def __init__(self, user_id: str):
        self.user_id   = user_id
        self.index_dir = settings.VECTOR_STORE_DIR / user_id
        self.index_path = self.index_dir / "index.faiss"
        self.meta_path  = self.index_dir / "metadata.json"
        self._index = None
        self._meta: Dict[int, str] = {}
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._load()

    def _make_empty_index(self):
        import faiss
        return faiss.IndexFlatIP(settings.EMBEDDING_DIMENSION)

    def _load(self) -> None:
        try:
            import faiss
        except ImportError:
            raise RuntimeError("faiss-cpu not installed. Run: pip install faiss-cpu")

        if self.index_path.exists() and self.meta_path.exists():
            try:
                self._index = faiss.read_index(str(self.index_path))
                raw = json.loads(self.meta_path.read_text())
                self._meta = {int(k): str(v) for k, v in raw.items()}
                logger.info("FAISS loaded: user=%s vectors=%d", self.user_id, self._index.ntotal)
            except Exception as exc:
                logger.warning("FAISS index corrupted, rebuilding empty: %s", exc)
                self._index = self._make_empty_index()
                self._meta  = {}
        else:
            self._index = self._make_empty_index()
            self._meta  = {}

    def _save(self) -> None:
        import faiss
        faiss.write_index(self._index, str(self.index_path))
        # JSON keys must be strings
        self.meta_path.write_text(json.dumps({str(k): v for k, v in self._meta.items()}))

    def add_vectors(self, chunk_ids: List[str], embeddings: np.ndarray) -> None:
        if not chunk_ids:
            return
        start_id = self._index.ntotal
        self._index.add(embeddings.astype(np.float32))
        for i, cid in enumerate(chunk_ids):
            self._meta[start_id + i] = str(cid)
        self._save()
        logger.info("Vectors added: user=%s new=%d total=%d",
                    self.user_id, len(chunk_ids), self._index.ntotal)

    def remove_by_chunk_ids(self, chunk_ids: List[str]) -> None:
        import faiss
        ids_to_remove = set(chunk_ids)
        # Capture old meta BEFORE mutating (this was the original bug)
        old_meta  = dict(self._meta)
        keep_rows = [row for row, cid in old_meta.items() if cid not in ids_to_remove]

        if not keep_rows:
            self._index = self._make_empty_index()
            self._meta  = {}
            self._save()
            return

        all_vecs  = self._index.reconstruct_n(0, self._index.ntotal)
        kept_vecs = np.array([all_vecs[r] for r in keep_rows], dtype=np.float32)
        kept_ids  = [old_meta[r] for r in keep_rows]

        self._index = self._make_empty_index()
        self._meta  = {}
        self.add_vectors(kept_ids, kept_vecs)

    def search(self, query_vector: np.ndarray, top_k: int = 5) -> List[Tuple[str, float]]:
        if self._index is None or self._index.ntotal == 0:
            return []
        k = min(top_k, self._index.ntotal)
        try:
            scores, indices = self._index.search(
                query_vector.reshape(1, -1).astype(np.float32), k
            )
        except Exception as exc:
            logger.error("FAISS search error: %s", exc)
            return []
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            cid = self._meta.get(int(idx))
            if cid:
                results.append((cid, float(score)))
        return results

    @property
    def total_vectors(self) -> int:
        return self._index.ntotal if self._index else 0


_index_cache: Dict[str, UserFAISSIndex] = {}


def get_user_index(user_id: str | UUID) -> UserFAISSIndex:
    key = str(user_id)
    if key not in _index_cache:
        _index_cache[key] = UserFAISSIndex(key)
    return _index_cache[key]


def invalidate_user_index(user_id: str | UUID) -> None:
    _index_cache.pop(str(user_id), None)
