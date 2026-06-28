---
name: hermes-repo-guide
description: Explain the hermes-agent codebase and generate a stored architecture digest. Use when onboarding to hermes-agent, asking how the repo works, where to start reading, or to refresh docs/architecture-map.md.
---

# Hermes Repo Guide

Helps a reader understand the `hermes-agent` codebase fast, and stores a
refreshable architecture digest at `docs/architecture-map.md` so future
sessions get durable context without relying on a code index.

This skill is a reading map + a digest generator. It does NOT replace
`AGENTS.md` (the authoritative guide) — it points at it and grounds it
with live counts from the current tree.

## When to Use

- Someone new is trying to understand how hermes-agent works.
- The question is "where do I start reading?" or "how does X subsystem fit in?"
- You want an up-to-date, stored snapshot of the repo's structure.

## Mental Model (state this first)

`run_agent.py` runs the conversation loop; `tools/` + `toolsets.py` decide
what an agent *can do*; `cli.py` / `gateway/` / `ui-tui/` decide *how you
reach it*; `plugins/` + `skills/` + profiles extend it without editing core.

```
tools/registry.py  ← every tool self-registers
        ↑
run_agent.py (AIAgent.run_conversation = the loop)
        ↓
model_tools.py (dispatch) · toolsets.py (which tools an agent gets)
Surfaces: cli.py · ui-tui/+tui_gateway/ · gateway/platforms/* · acp_adapter/
Extend:   tools/ · plugins/ · skills/ · cron/ · profiles
```

## Where to Start Reading (canonical order)

1. `AGENTS.md` — authoritative architecture guide. Read through "AIAgent Class".
2. `run_agent.py` → `run_conversation()` (the loop) + `AIAgent.__init__` signature only.
3. `tools/registry.py` (small) → then `tools/todo_tool.py` for the register pattern.
4. `model_tools.py` → `discover_builtin_tools()`, `handle_function_call()`.
5. `toolsets.py` → `TOOLSETS` dict + `_HERMES_CORE_TOOLS`.
6. `cli.py` → `HermesCLI.process_command()` (how a surface drives the agent).
7. One subsystem of interest: `gateway/`, `cron/`, `plugins/`, or kanban
   (`hermes_cli/kanban_db.py` docstring first).

## Subsystem Map

| Want to understand… | Read |
|---|---|
| Core loop / agent | `run_agent.py`, `agent/` |
| Tools & dispatch | `tools/registry.py`, `model_tools.py`, `toolsets.py` |
| Interactive CLI | `cli.py`, `hermes_cli/commands.py` |
| Terminal UI | `ui-tui/src/`, `tui_gateway/server.py` |
| Messaging | `gateway/run.py`, `gateway/platforms/*` |
| Sessions/state | `hermes_state.py` |
| Plugins | `hermes_cli/plugins.py`, `plugins/*` |
| Skills | `skills/`, `optional-skills/`, `tools/skills_hub.py` |
| Scheduled jobs | `cron/jobs.py`, `cron/scheduler.py` |
| Multi-agent board | `hermes_cli/kanban*.py`, `tools/kanban_tools.py` |
| Config | `hermes_cli/config.py` (`DEFAULT_CONFIG`) |

## How to Run (generate / refresh the digest)

Generate a fresh, grounded architecture digest:

```bash
python .cursor/skills/hermes-repo-guide/scripts/repo_map.py
```

This writes `docs/architecture-map.md` with live counts (tools, toolsets,
gateway platforms, skills, plugins, tests) and line counts of the
load-bearing entry points. Read that file first in future sessions — it is
the cheapest way to reload repo context.

If `python` is unavailable, read `AGENTS.md` + the Subsystem Map above instead.

## Indexing note

To make Cursor's own semantic search (`SemanticSearch`) work on this repo,
enable Cursor's built-in Codebase Indexing (Settings → Indexing & Docs).
An external indexer (e.g. CocoIndex) does NOT plug into Cursor's semantic
search; only use one if you are building a standalone RAG/knowledge-graph
product that the Hermes agent itself queries via a tool/MCP.

## Procedure

1. State the Mental Model (above) in your own words for the reader.
2. Run the digest script; if it succeeds, summarize `docs/architecture-map.md`.
3. Give the reader the "Where to Start Reading" order, trimmed to their goal.
4. For a specific subsystem, open the file from the Subsystem Map and trace
   one concrete flow (e.g. a slash command, a tool call, a gateway message).

## Pitfalls

- Don't read 12k-line files end to end. Jump to the named function/section.
- Don't claim semantic search is available without checking — it needs the
  Cursor index enabled for this workspace.
- File counts drift; trust the freshly generated digest, not memorized numbers.

## Verification

- `docs/architecture-map.md` exists and its counts are non-zero.
- The reading order points at files that actually exist in the tree.
