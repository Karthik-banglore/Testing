# Future Phase: graph-RAG / agentic-RAG

The shipped skill is the **semantic lens**: vector search that answers
"where / how is X done?" by returning the most relevant code chunks. This
document describes the **structural lens** and the **agentic loop** that build
on top of the exact same SQLite index, without rewriting it.

## Why a second lens

Vector retrieval is great at locating *specific* code but weak at
*whole-architecture* questions ("how do the gateway, the agent loop, and the
tool registry connect?"). That answer is spread across many files and is about
*relationships*, not similarity. A graph captures relationships directly.

```mermaid
flowchart TD
    Q["Question about the codebase"] --> Kind{"structure or detail?"}
    Kind -->|"how do pieces connect"| Graph["graph-RAG: entities + edges"]
    Kind -->|"where/how is feature X"| Vec["vector RAG (shipped)"]
    Graph --> Answer["agent composes both"]
    Vec --> Answer
```

## Layer 1: graph-RAG (structural)

Build a knowledge graph of code entities and the edges between them:

- Nodes: modules, classes, functions.
- Edges: `imports`, `defines`, `calls`, `inherits`.
- Derived signals: "god nodes" (highest fan-in/out), community/subsystem
  clusters, dependency direction.

Two ways to get this:

1. Install **graphify** (recommended, fast): an AST-only tool (no API cost,
   deterministic, refreshable via `graphify update .`) that emits a
   `graphify-out/` artifact with a `GRAPH_REPORT.md` (god nodes + community
   structure) plus a browsable wiki. See
   https://github.com/safishamsi/graphify.
2. Build a **mini-graph ourselves** (more learning): reuse `chunker.py`'s
   tree-sitter parse to walk each file's AST, extract `import` / `class` /
   `def` / call nodes, and write a `graph` table alongside `chunks`:

   ```sql
   CREATE TABLE nodes (id INTEGER PRIMARY KEY, kind TEXT, name TEXT, path TEXT, line INTEGER);
   CREATE TABLE edges (src INTEGER, dst INTEGER, kind TEXT);
   ```

   Then answer structural queries with graph algorithms (degree for hubs,
   connected components for subsystems, BFS for "what depends on X").

The graph reuses the same parse and the same DB; vectors and graph live side
by side, keyed by `path`/`line`, so a hit in one lens can jump to the other.

## Layer 2: agentic-RAG (multi-hop)

Wrap retrieval in a small agent loop instead of a single top-k lookup. Expose
three tools over the existing index:

- `keyword_search(term)` -> exact-substring matches over `chunks.text`.
- `semantic_search(question, k)` -> the shipped cosine top-k.
- `chunk_read(path, start, end)` -> fetch a specific chunk / expand context.

The loop is the same shape as Hermes' `run_agent.py` (see
`website/docs/developer-guide/agent-loop.md`):

```python
while steps_left and not done:
    action = llm(question, history, tools=[keyword_search, semantic_search, chunk_read])
    if action.is_answer:
        return action.answer
    history.append(run_tool(action))   # multi-hop: gather, then refine
```

This lets the model chain retrievals: find a class with `semantic_search`,
follow its callers via the graph, then `chunk_read` the exact methods before
answering — far stronger than one-shot retrieval for architecture questions.

## Composition

- Detail / "where is X" -> Layer-0 vector search (shipped).
- Structure / "how is it organized" -> Layer-1 graph.
- Open-ended / "explain the architecture" -> Layer-2 agent using both.

All three share one index and one parser, so each layer is an additive module,
not a rewrite.

## Scale note

Brute-force numpy cosine is fine to roughly 1,000,000 vectors. Beyond that,
swap the storage/search in `index.py` + `query.py` for
[`sqlite-vec`](https://github.com/asg017/sqlite-vec) (ANN, on-disk) behind the
same `embed()` / query interface; nothing else changes.
