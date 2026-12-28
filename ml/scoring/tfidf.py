"""TF-IDF cosine similarity.

The vectoriser is fitted on a small background corpus of job descriptions bundled in
``ml/data/background_corpus.txt`` plus the documents being compared, so IDF weights reflect
how distinctive a term is across typical job text (fitting on just two documents would make
IDF almost meaningless).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..preprocessing.text import preprocess_for_similarity

_CORPUS_PATH = Path(__file__).resolve().parent.parent / "data" / "background_corpus.txt"


@lru_cache(maxsize=1)
def background_corpus() -> tuple[str, ...]:
    if not _CORPUS_PATH.exists():
        return ()
    docs = [d.strip() for d in _CORPUS_PATH.read_text(encoding="utf-8").split("\n---\n")]
    return tuple(preprocess_for_similarity(d) for d in docs if d)


def tfidf_similarity_matrix(queries: list[str], docs: list[str]) -> np.ndarray:
    """Cosine similarity (len(queries) x len(docs)) using unigram+bigram TF-IDF."""
    q = [preprocess_for_similarity(t) for t in queries]
    d = [preprocess_for_similarity(t) for t in docs]
    if not any(q) or not any(d):
        return np.zeros((len(queries), len(docs)))
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1, token_pattern=r"(?u)\S+")
    vec.fit(list(background_corpus()) + q + d)
    return cosine_similarity(vec.transform(q), vec.transform(d))


def tfidf_similarity(a: str, b: str) -> float:
    return float(tfidf_similarity_matrix([a], [b])[0, 0])
