---
name: latex-learning-docs
description: Write LaTeX docs that teach code line by line.
version: 0.1.0
author: karthikbt, Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [documentation, latex, teaching, learning]
    category: productivity
---

# LaTeX Learning Docs Skill

Turns a set of source scripts into a LaTeX study document that explains the
code in plain English and teaches every Python built-in and library function
it uses. The goal is a learner-facing artifact: source files stay clean, and
all the deep teaching lives in the `.tex` document.

## When to Use

- After building a small project, to produce a teaching write-up of it.
- When the user wants to "learn" a codebase rather than just run it.

Do not use it for API reference docs or user manuals; this skill is for
line-by-line teaching.

## Prerequisites

- A LaTeX toolchain to compile the output to PDF (e.g. `pdflatex` from
  TeX Live). Generating the `.tex` needs no toolchain; compiling does.
- Read access to the scripts being documented (use the `read_file` tool).

## How to Run

1. Copy `templates/learning-doc.tex` to the output path (e.g.
   `docs/learning/<project>.tex`).
2. Fill in the title block and one section per script.
3. Compile (optional): `pdflatex <project>.tex` (run twice for the TOC).

## Quick Reference

| Asset | Purpose |
|-------|---------|
| `templates/learning-doc.tex` | Preamble + section scaffold (listings, hyperref) |
| `references/python-builtins.md` | Plain-English glossary of common built-ins to reuse |

## Procedure

For each script to document:

1. Read the full script with `read_file`.
2. Add a `\section{}` named after the script. Inside it:
   - A short "Purpose" paragraph.
   - The full code in a `lstlisting` block (use the `python` style from the
     template).
   - A "Line by line" subsection: walk the code in order, explaining what each
     meaningful line/block does and why.
3. While walking the code, collect every Python built-in or library function
   used (e.g. `open`, `enumerate`, `sorted`, `json.dumps`, `pathlib.Path`,
   `hashlib.sha256`, `sqlite3.connect`, `argparse`, `np.argpartition`). Add a
   one-line plain-English explanation for each to the "Built-ins and Library
   Functions" glossary section. Draw wording from
   `references/python-builtins.md` and extend it for anything not listed.
4. Add a "Concepts" section explaining the domain ideas the code embodies
   (for a RAG project: embeddings, cosine similarity, ASTs/tree-sitter,
   incremental indexing via content hashing).

Teaching contract: EVERY built-in / library function that appears in the code
must have a glossary entry. Do not skip "obvious" ones (`len`, `range`,
`print`) — the document is for a learner.

## Pitfalls

- LaTeX special characters in code are handled by `lstlisting` (verbatim), so
  put code there, not in normal text.
- Run `pdflatex` twice so the table of contents resolves.
- Keep prose in your own words; do not paste docstrings as the explanation.

## Verification

- The `.tex` has one section per documented script plus a glossary and a
  concepts section.
- Every function/built-in appearing in the listings is present in the
  glossary (spot-check a few).
- `pdflatex` compiles without errors if a toolchain is available.
