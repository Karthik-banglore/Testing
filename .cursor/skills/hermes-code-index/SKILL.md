---
name: hermes-code-index
description: Semantic code search over any repo, offline and local.
version: 0.1.0
author: karthikbt, Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [rag, code-search, embeddings, offline]
    category: research
---

# Hermes Code Index Skill

Local, offline, free semantic code search. Indexes any repository into a
SQLite vector store (tree-sitter chunks + sentence-transformers embeddings),
then answers plain-English questions by returning the most relevant code
chunks with their `file:line` location. It does NOT modify code, call any
paid API, or require a running model server.

## When to Use

- The user asks "where/how is X done?" about a codebase.
- You need to locate code by meaning rather than by an exact string.
- You want a portable retrieval index that any agent can query.

Do not use it for exact-symbol lookups (use `search_files`) or for
whole-architecture structure questions (that is the graph-RAG future phase
documented in `PLAN.md`).

## Prerequisites

- A complete CPython 3.11+ interpreter (must include the `_ctypes` stdlib
  module, which `torch` and `tree_sitter_language_pack` require) with the
  packages in `requirements.txt` installed: `pip install -r requirements.txt`.
- First run downloads the embedding model (~130 MB) once; after that it is
  fully offline.
- On this machine the system Python 3.13 was built without `_ctypes`, so a
  dedicated uv-managed venv is used. Run the scripts with that interpreter:
  `/home/karthikbt/.cache/code-index/.venv/bin/python scripts/<script>.py`.
  (CPU-only torch is installed there; no GPU needed for the default model.)

## How to Run

**Bootstrap (recommended)** — create the index if missing, otherwise incremental update:

```bash
.cursor/skills/hermes-code-index/bootstrap_code_index.sh
```

From anywhere:

```bash
.cursor/skills/hermes-code-index/bootstrap_code_index.sh --root ~/hermes-agent
```

Check whether an index already exists:

```bash
.cursor/skills/hermes-code-index/bootstrap_code_index.sh --status
```

Index manually (same engine the bootstrap calls):

```bash
python scripts/index.py --root .
```

Ask a question:

```bash
python scripts/query.py "where are device-file reads blocked?"
```

`--root` defaults to the current directory, so you normally point both at the
repository the editor has open.

## Quick Reference

| Script | Purpose |
|--------|---------|
| `bootstrap_code_index.sh` | **Start here**: create index if missing, else incremental update |
| `scripts/bootstrap.py` | Python entry point used by the shell wrapper |
| `scripts/chunker.py` | Split a file into semantic chunks (tree-sitter / line-window / pypdf) |
| `scripts/embed_backends.py` | Turn text into vectors (bge-small default, Ollama optional) |
| `scripts/index.py` | Walk repo, hash files, chunk, embed, upsert into SQLite |
| `scripts/query.py` | Embed a question, numpy cosine top-k, print `file:line` + code |

Database location: `~/.cache/code-index/<repo-slug>.db` (one per repo).

## Procedure

To answer a code question with this skill:

1. Ensure the index exists / is fresh: run
   `.cursor/skills/hermes-code-index/bootstrap_code_index.sh` (or
   `python scripts/index.py --root .` — incremental; only changed files are
   re-embedded).
2. Run `python scripts/query.py "<the user's question>" --root .`.
3. Read the returned chunks and explain the code in plain English, citing the
   printed `file:line` locations.

## Pitfalls

- The first `index.py` run is slow (model download + full embed); later runs
  are fast because unchanged files are skipped via a per-file sha256 hash.
- Binary files are skipped; `.pdf` text is extracted with `pypdf` if installed.
- Brute-force cosine is used (fast to ~1M chunks). Beyond that, switch the
  storage/search to `sqlite-vec` as noted in `PLAN.md`.

## Verification

- `python scripts/index.py --root .` builds a non-empty DB and prints chunk /
  skip counts; re-running immediately reports most files skipped.
- A query like "where are device-file reads blocked?" surfaces
  `tools/file_tools.py` chunks in the top results.
