"""Build (or incrementally update) the semantic index for a repository.

Walks the repo, hashes each file (sha256), and only re-chunks + re-embeds
files whose content changed since the last run. Chunks and their vectors are
stored in a per-repo SQLite database at
``~/.cache/code-index/<repo-slug>.db``.

Usage:
    python index.py                 # index the current directory
    python index.py --root ~/proj   # index another repo
    python index.py --rebuild       # discard and rebuild from scratch
    python index.py -v              # per-file logging
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

from chunker import chunk_file
from embed_backends import backend_id, embed


IGNORE_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".cache", "dist", "build",
    ".next", ".turbo", ".idea", ".vscode", "target", ".tox", ".gradle",
    "site-packages", ".cursor", ".egg-info", "vendor", ".terraform",
}
IGNORE_FILES = {
    "uv.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "poetry.lock", "Cargo.lock", "composer.lock",
}
MAX_FILE_BYTES = 1_500_000  # skip files larger than ~1.5 MB
EMBED_BATCH = 256           # chunks embedded + inserted per flush


def db_path_for(root: Path) -> Path:
    root = root.resolve()
    slug = root.name or "root"
    digest = hashlib.sha1(str(root).encode("utf-8")).hexdigest()[:8]
    base = Path.home() / ".cache" / "code-index"
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{slug}-{digest}.db"


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS chunks (
            id        INTEGER PRIMARY KEY,
            path      TEXT NOT NULL,
            start     INTEGER,
            end       INTEGER,
            text      TEXT NOT NULL,
            file_hash TEXT NOT NULL,
            vector    TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_chunks_path ON chunks(path);
        CREATE TABLE IF NOT EXISTS files (
            path      TEXT PRIMARY KEY,
            file_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS meta (
            key   TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )
    conn.commit()


def _get_meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def _set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO meta(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def _wipe(conn: sqlite3.Connection) -> None:
    conn.executescript("DELETE FROM chunks; DELETE FROM files;")
    conn.commit()


def _hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def _walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in IGNORE_DIRS and not d.startswith(".")
        ]
        for name in filenames:
            if name in IGNORE_FILES or name.startswith("."):
                continue
            abs_path = Path(dirpath) / name
            try:
                if abs_path.is_symlink() or abs_path.stat().st_size > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue
            rel = os.path.relpath(abs_path, root).replace(os.sep, "/")
            yield rel, abs_path


def build_index(root: Path, db_path: Path, rebuild: bool, verbose: bool) -> dict:
    conn = sqlite3.connect(str(db_path))
    try:
        _ensure_schema(conn)

        current_backend = backend_id()
        stored_backend = _get_meta(conn, "backend")
        if rebuild or (stored_backend is not None and stored_backend != current_backend):
            if verbose and stored_backend and stored_backend != current_backend:
                print(f"  embedding backend changed "
                      f"({stored_backend} -> {current_backend}); rebuilding")
            _wipe(conn)
        _set_meta(conn, "backend", current_backend)
        conn.commit()

        known = {row[0]: row[1] for row in conn.execute("SELECT path, file_hash FROM files")}
        seen: set[str] = set()
        changed: list[tuple[str, Path, str]] = []

        for rel, abs_path in _walk(root):
            seen.add(rel)
            file_hash = _hash_file(abs_path)
            if known.get(rel) == file_hash:
                continue
            changed.append((rel, abs_path, file_hash))

        deleted = [p for p in known if p not in seen]

        stats = {
            "scanned": len(seen),
            "changed": len(changed),
            "skipped": len(seen) - len(changed),
            "deleted": len(deleted),
            "chunks_added": 0,
        }

        for rel in deleted:
            conn.execute("DELETE FROM chunks WHERE path = ?", (rel,))
            conn.execute("DELETE FROM files WHERE path = ?", (rel,))
        if deleted:
            conn.commit()

        if not changed:
            total = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            stats["total_chunks"] = total
            return stats

        print(f"  embedding {len(changed)} changed file(s) "
              f"(first run downloads the model)...")

        pending: list[tuple[str, int, int, str, str]] = []

        def flush() -> None:
            if not pending:
                return
            texts = [row[3] for row in pending]
            vectors = embed(texts)
            payload = [
                (row[0], row[1], row[2], row[3], row[4],
                 json.dumps(vectors[i].tolist()))
                for i, row in enumerate(pending)
            ]
            conn.executemany(
                "INSERT INTO chunks(path, start, end, text, file_hash, vector) "
                "VALUES(?, ?, ?, ?, ?, ?)",
                payload,
            )
            conn.commit()
            stats["chunks_added"] += len(payload)
            pending.clear()

        for rel, abs_path, file_hash in changed:
            conn.execute("DELETE FROM chunks WHERE path = ?", (rel,))
            chunks = chunk_file(abs_path)
            for c in chunks:
                pending.append((rel, c.start, c.end, c.text, file_hash))
                if len(pending) >= EMBED_BATCH:
                    flush()
            conn.execute(
                "INSERT INTO files(path, file_hash) VALUES(?, ?) "
                "ON CONFLICT(path) DO UPDATE SET file_hash = excluded.file_hash",
                (rel, file_hash),
            )
            if verbose:
                print(f"    {rel}: {len(chunks)} chunk(s)")

        flush()

        total = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        stats["total_chunks"] = total
        return stats
    finally:
        conn.close()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Build the semantic code index.")
    parser.add_argument("--root", default=".", help="repo root to index (default: .)")
    parser.add_argument("--db", default=None, help="override the SQLite path")
    parser.add_argument("--rebuild", action="store_true", help="discard and rebuild")
    parser.add_argument("-v", "--verbose", action="store_true", help="per-file logging")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2
    db_path = Path(args.db).resolve() if args.db else db_path_for(root)

    print(f"indexing {root}")
    print(f"database {db_path}")
    started = time.time()
    stats = build_index(root, db_path, args.rebuild, args.verbose)
    elapsed = time.time() - started

    print(
        "done: "
        f"{stats['scanned']} scanned, "
        f"{stats['changed']} changed, "
        f"{stats['skipped']} skipped, "
        f"{stats['deleted']} deleted, "
        f"+{stats['chunks_added']} chunks "
        f"({stats.get('total_chunks', 0)} total) "
        f"in {elapsed:.1f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
