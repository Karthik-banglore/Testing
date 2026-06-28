"""Turn text into normalized embedding vectors.

One small interface -- ``embed(texts) -> np.ndarray`` -- with two swappable
backends selected by environment variable:

  HERMES_INDEX_EMBED_BACKEND   "sentence-transformers" (default) | "ollama"
  HERMES_INDEX_EMBED_MODEL     override the model name for either backend
  HERMES_INDEX_OLLAMA_URL      Ollama base URL (default http://localhost:11434)

Vectors are L2-normalized, so cosine similarity is just a dot product.

Defaults:
  sentence-transformers -> BAAI/bge-small-en-v1.5 (384d, offline after first
  download). Swap to a code-specific model (e.g. jinaai/jina-embeddings-v2-
  base-code) by setting HERMES_INDEX_EMBED_MODEL.

Run directly to embed a probe string and print the dimensionality:

    python embed_backends.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request

import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError:  # only required for the default backend
    SentenceTransformer = None


DEFAULT_ST_MODEL = "BAAI/bge-small-en-v1.5"
DEFAULT_OLLAMA_MODEL = "nomic-embed-text"

_st_cache: dict[str, "SentenceTransformer"] = {}


def _backend_name() -> str:
    return os.environ.get("HERMES_INDEX_EMBED_BACKEND", "sentence-transformers").lower()


def _model_name() -> str:
    override = os.environ.get("HERMES_INDEX_EMBED_MODEL")
    if override:
        return override
    return DEFAULT_OLLAMA_MODEL if _backend_name() == "ollama" else DEFAULT_ST_MODEL


def _ollama_url() -> str:
    return os.environ.get("HERMES_INDEX_OLLAMA_URL", "http://localhost:11434").rstrip("/")


def backend_id() -> str:
    """Stable identifier used to detect when the index must be rebuilt."""
    return f"{_backend_name()}:{_model_name()}"


def _st_model() -> "SentenceTransformer":
    name = _model_name()
    if name not in _st_cache:
        if SentenceTransformer is None:
            raise RuntimeError(
                "sentence-transformers is not installed; run "
                "`pip install -r requirements.txt`"
            )
        _st_cache[name] = SentenceTransformer(name)
    return _st_cache[name]


def _st_embed(texts: list[str]) -> np.ndarray:
    model = _st_model()
    arr = model.encode(
        list(texts),
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return np.asarray(arr, dtype="float32")


def _ollama_embed(texts: list[str]) -> np.ndarray:
    url = _ollama_url() + "/api/embeddings"
    model = _model_name()
    rows = []
    for text in texts:
        payload = json.dumps({"model": model, "prompt": text}).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        vec = np.asarray(data["embedding"], dtype="float32")
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        rows.append(vec)
    if not rows:
        return np.zeros((0, 0), dtype="float32")
    return np.vstack(rows)


def embed(texts) -> np.ndarray:
    """Embed a list of strings into an (n, dim) float32, L2-normalized array."""
    texts = list(texts)
    if not texts:
        return np.zeros((0, 0), dtype="float32")
    if _backend_name() == "ollama":
        return _ollama_embed(texts)
    return _st_embed(texts)


def embedding_dim() -> int:
    """Return the embedding dimensionality of the active backend."""
    return int(embed(["dimension probe"]).shape[1])


def _main() -> int:
    vec = embed(["hello world", "def add(a, b): return a + b"])
    print(f"backend  : {backend_id()}")
    print(f"shape    : {vec.shape}")
    print(f"sample[0]: {vec[0][:5].tolist()} ...")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
