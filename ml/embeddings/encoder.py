"""Sentence-embedding encoder with graceful fallback.

The default model is ``sentence-transformers/all-MiniLM-L6-v2`` (~90 MB, 384-dim), chosen
because it is fast on CPU and small enough for free-tier hosting. Override with the
``EMBEDDING_MODEL`` environment variable, or set ``EMBEDDINGS_ENABLED=false`` to disable.

If the model cannot be loaded (no internet on first run, library missing, low memory),
``get_encoder()`` returns ``None`` and the matcher falls back to TF-IDF-only text
similarity. The match result always reports which method was actually used.
"""
from __future__ import annotations

import logging
import os
import threading

import numpy as np

log = logging.getLogger(__name__)

DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
_lock = threading.Lock()
_encoder: "Encoder | None" = None
_load_attempted = False
_load_error: str | None = None


class Encoder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer  # heavy import, done lazily

        self.model_name = model_name
        self._model = SentenceTransformer(model_name, device="cpu")
        self._cache: dict[str, np.ndarray] = {}

    def encode(self, texts: list[str]) -> np.ndarray:
        missing = [t for t in texts if t not in self._cache]
        if missing:
            vecs = self._model.encode(missing, batch_size=16, normalize_embeddings=True,
                                      show_progress_bar=False, convert_to_numpy=True)
            for t, v in zip(missing, vecs):
                if len(self._cache) > 2000:
                    self._cache.clear()
                self._cache[t] = v
        return np.vstack([self._cache[t] for t in texts])


def embeddings_enabled() -> bool:
    return os.getenv("EMBEDDINGS_ENABLED", "true").lower() not in {"0", "false", "no"}


def get_encoder() -> Encoder | None:
    global _encoder, _load_attempted, _load_error
    if not embeddings_enabled():
        return None
    if _load_attempted:
        return _encoder
    with _lock:
        if not _load_attempted:
            name = os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL)
            try:
                _encoder = Encoder(name)
                log.info("Loaded sentence-transformer model %s", name)
            except Exception as exc:  # pragma: no cover - depends on environment
                _load_error = f"{type(exc).__name__}: {exc}"[:300]
                log.warning("Embedding model unavailable (%s); using TF-IDF fallback", _load_error)
                _encoder = None
            _load_attempted = True
    return _encoder


def encoder_status() -> dict:
    enc = get_encoder() if embeddings_enabled() else None
    return {
        "enabled": embeddings_enabled(),
        "loaded": enc is not None,
        "model": enc.model_name if enc else os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL),
        "error": _load_error,
    }


def cosine_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-12)
    b = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-12)
    return np.clip(a @ b.T, -1.0, 1.0)
