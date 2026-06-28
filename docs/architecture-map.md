# Hermes Agent — Architecture Map (generated)

*Generated 2026-06-25 06:44 UTC by `.cursor/skills/hermes-repo-guide`. Re-run the
skill's `repo_map.py` to refresh. `AGENTS.md` remains authoritative.*

## Mental model

`run_agent.py` runs the loop; `tools/` + `toolsets.py` decide what an
agent can do; `cli.py` / `gateway/` / `ui-tui/` decide how you reach it;
`plugins/` + `skills/` + profiles extend it without editing core.

## At-a-glance counts


| Thing                  | Count |
| ---------------------- | ----- |
| Built-in tools         | 77    |
| Gateway platforms      | 29    |
| Cron files             | 2     |
| Agent internals        | 79    |
| Skills (SKILL.md)      | 90    |
| Plugin directories     | 16    |
| Test files (test_*.py) | 1193  |


## Load-bearing entry points


| File                      | Lines  | Role                                           |
| ------------------------- | ------ | ---------------------------------------------- |
| `run_agent.py`            | 4,348  | AIAgent + the core conversation loop           |
| `model_tools.py`          | 923    | tool discovery + handle_function_call dispatch |
| `toolsets.py`             | 876    | TOOLSETS dict; which tools each platform gets  |
| `cli.py`                  | 14,875 | HermesCLI interactive orchestrator             |
| `hermes_state.py`         | 3,279  | SQLite session store (FTS5 search)             |
| `hermes_cli/config.py`    | 5,612  | DEFAULT_CONFIG + config loaders                |
| `hermes_cli/commands.py`  | 1,819  | central slash-command registry                 |
| `gateway/run.py`          | 18,423 | messaging gateway runner                       |
| `cron/scheduler.py`       | 1,972  | scheduled-jobs tick loop                       |
| `hermes_cli/kanban_db.py` | 6,674  | multi-agent kanban board (schema + dispatcher) |


## Top-level directories

`acp_adapter`, `acp_registry`, `agent`, `assets`, `cron`, `datagen-config-examples`, `docker`, `docs`, `gateway`, `hermes_agent.egg-info`, `hermes_cli`, `infographic`, `locales`, `nix`, `optional-skills`, `packaging`, `plans`, `plugins`, `providers`, `scripts`, `skills`, `tests`, `tools`, `tui_gateway`, `ui-tui`, `web`, `website`

## Where to start reading

1. `AGENTS.md` (through "AIAgent Class")
2. `run_agent.py` → `run_conversation()` + `__init_`_ signature
3. `tools/registry.py` → `tools/todo_tool.py` (register pattern)
4. `model_tools.py` → `discover_builtin_tools()`, `handle_function_call()`
5. `toolsets.py` → `TOOLSETS` + `_HERMES_CORE_TOOLS`
6. `cli.py` → `HermesCLI.process_command()`
7. One subsystem: `gateway/`, `cron/`, `plugins/`, or kanban

