"""Semantic search over a repository's index.

Embeds the question, compares it against every stored chunk vector with
numpy brute-force cosine similarity, and prints the top matches with their
``path:start-end`` location and code.

Usage:
    python query.py "where are device-file reads blocked?"
    python query.py "how is the agent loop implemented?" --root ~/proj --k 5
    python query.py "..." --full        # print full chunk text, not a preview
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np

from embed_backends import backend_id, embed
from index import db_path_for


PREVIEW_LINES = 25
PREVIEW_CHARS = 1600


def _load_matrix(conn: sqlite3.Connection):
    """Return (rows, matrix) where matrix is (n, dim) float32 of all vectors."""
    rows = []
    vectors = []
    for chunk_id, path, start, end, text, vector in conn.execute(
        "SELECT id, path, start, end, text, vector FROM chunks"
    ):
        if not vector:
            continue
        rows.append((chunk_id, path, start, end, text))
        vectors.append(json.loads(vector))
    if not vectors:
        return rows, np.zeros((0, 0), dtype="float32")
    return rows, np.asarray(vectors, dtype="float32")


def _top_k(matrix: np.ndarray, query_vec: np.ndarray, k: int):
    sims = matrix @ query_vec
    k = min(k, sims.shape[0])
    if k <= 0:
        return []
    part = np.argpartition(-sims, k - 1)[:k]
    order = part[np.argsort(-sims[part])]
    return [(int(i), float(sims[i])) for i in order]


def _preview(text: str, full: bool) -> str:
    if full:
        return text
    lines = text.splitlines()
    clipped = "\n".join(lines[:PREVIEW_LINES])
    if len(clipped) > PREVIEW_CHARS:
        clipped = clipped[:PREVIEW_CHARS] + " ..."
    elif len(lines) > PREVIEW_LINES:
        clipped += "\n    ..."
    return clipped


def search(question: str, root: Path, db_path: Path, k: int, full: bool) -> int:
    if not db_path.exists():
        print(f"no index found at {db_path}", file=sys.stderr)
        print("run:  python index.py --root .", file=sys.stderr)
        return 1

    conn = sqlite3.connect(str(db_path))
    try:
        stored = conn.execute(
            "SELECT value FROM meta WHERE key = 'backend'"
        ).fetchone()
        if stored and stored[0] != backend_id():
            print(f"warning: index built with '{stored[0]}' but active backend is "
                  f"'{backend_id()}'; re-run index.py for accurate results",
                  file=sys.stderr)

        rows, matrix = _load_matrix(conn)
        if matrix.shape[0] == 0:
            print(f"index at {db_path} is empty; run index.py first", file=sys.stderr)
            return 1

        query_vec = embed([question])[0]
        hits = _top_k(matrix, query_vec, k)

        print(f"query: {question}")
        print(f"index: {db_path}  ({matrix.shape[0]} chunks)\n")
        for rank, (i, score) in enumerate(hits, 1):
            _id, path, start, end, text = rows[i]
            print(f"#{rank}  score={score:.3f}  {path}:{start}-{end}")
            print(_preview(text, full))
            print()
        return 0
    finally:
        conn.close()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Semantic search over a code index.")
    parser.add_argument("question", help="plain-English question")
    parser.add_argument("--root", default=".", help="repo root (default: .)")
    parser.add_argument("--db", default=None, help="override the SQLite path")
    parser.add_argument("--k", type=int, default=8, help="number of results (default: 8)")
    parser.add_argument("--full", action="store_true", help="print full chunk text")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    db_path = Path(args.db).resolve() if args.db else db_path_for(root)
    return search(args.question, root, db_path, args.k, args.full)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
