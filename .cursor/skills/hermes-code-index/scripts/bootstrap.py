"""Bootstrap the semantic code index for a repository.

If no index exists (or it is empty), runs a full build (slow on first run).
If an index already exists, runs an incremental update (fast when nothing
changed).

Usage:
    python bootstrap.py                  # index cwd
    python bootstrap.py --root ~/proj     # index another repo
    python bootstrap.py --rebuild          # force full rebuild
    python bootstrap.py --status           # print index status and exit

Environment:
    CODE_INDEX_PYTHON   override the Python interpreter path
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from index import db_path_for  # noqa: E402


def resolve_python() -> Path:
    """Pick an interpreter: env override, cached venv, then current."""
    override = os.environ.get("CODE_INDEX_PYTHON")
    if override:
        return Path(override)
    cached = Path.home() / ".cache" / "code-index" / ".venv" / "bin" / "python"
    if cached.is_file():
        return cached
    return Path(sys.executable)


def index_status(root: Path, db_path: Path | None = None) -> dict:
    """Return basic stats about the index for *root*."""
    db = db_path or db_path_for(root)
    info = {"db_path": str(db), "exists": False, "chunks": 0, "files": 0}
    if not db.is_file():
        return info
    try:
        conn = sqlite3.connect(str(db))
        try:
            info["exists"] = True
            info["chunks"] = conn.execute(
                "SELECT COUNT(*) FROM chunks"
            ).fetchone()[0]
            info["files"] = conn.execute(
                "SELECT COUNT(*) FROM files"
            ).fetchone()[0]
        finally:
            conn.close()
    except sqlite3.Error:
        info["exists"] = False
    return info


def run_index(python: Path, root: Path, rebuild: bool, verbose: bool) -> int:
    """Delegate to index.py as a subprocess (same cwd semantics as manual run)."""
    cmd = [str(python), str(SCRIPT_DIR / "index.py"), "--root", str(root)]
    if rebuild:
        cmd.append("--rebuild")
    if verbose:
        cmd.append("-v")
    print(f"running: {' '.join(cmd)}", flush=True)
    result = subprocess.run(cmd, cwd=str(root))
    return int(result.returncode)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bootstrap the semantic code index (create or incremental update)."
    )
    parser.add_argument("--root", default=".", help="repo root (default: .)")
    parser.add_argument(
        "--rebuild", action="store_true", help="discard and rebuild from scratch"
    )
    parser.add_argument(
        "--status", action="store_true", help="print index status and exit"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="per-file logging")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2

    db_path = db_path_for(root)
    status = index_status(root, db_path)

    if args.status:
        print(f"root   : {root}")
        print(f"db     : {status['db_path']}")
        print(f"exists : {status['exists']}")
        print(f"chunks : {status['chunks']}")
        print(f"files  : {status['files']}")
        return 0

    python = resolve_python()
    has_index = status["exists"] and status["chunks"] > 0

    if args.rebuild:
        print(f"rebuilding index for {root}", flush=True)
    elif not has_index:
        print(f"no index found at {db_path}", flush=True)
        print(
            "first run downloads the embedding model and may take a long time on CPU",
            flush=True,
        )
    else:
        print(
            f"index found ({status['chunks']} chunks, {status['files']} files)",
            flush=True,
        )
        print("running incremental update (unchanged files are skipped)", flush=True)

    print(f"python : {python}", flush=True)
    return run_index(python, root, args.rebuild, args.verbose)


if __name__ == "__main__":
    raise SystemExit(main())
