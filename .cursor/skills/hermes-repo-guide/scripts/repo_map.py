#!/usr/bin/env python3
"""Generate a grounded architecture digest for the hermes-agent repo.

Walks the tree (stdlib only, cross-platform) and writes a Markdown digest
to ``docs/architecture-map.md`` with live counts and entry-point line
counts. Intended to be re-run whenever the repo shifts so future sessions
can reload context cheaply.

Usage:
    python .cursor/skills/hermes-repo-guide/scripts/repo_map.py [--root PATH] [--print]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import subprocess
from pathlib import Path

# Load-bearing entry points worth a line count, with a one-line role.
ENTRY_POINTS: list[tuple[str, str]] = [
    ("run_agent.py", "AIAgent + the core conversation loop"),
    ("model_tools.py", "tool discovery + handle_function_call dispatch"),
    ("toolsets.py", "TOOLSETS dict; which tools each platform gets"),
    ("cli.py", "HermesCLI interactive orchestrator"),
    ("hermes_state.py", "SQLite session store (FTS5 search)"),
    ("hermes_cli/config.py", "DEFAULT_CONFIG + config loaders"),
    ("hermes_cli/commands.py", "central slash-command registry"),
    ("gateway/run.py", "messaging gateway runner"),
    ("cron/scheduler.py", "scheduled-jobs tick loop"),
    ("hermes_cli/kanban_db.py", "multi-agent kanban board (schema + dispatcher)"),
]

# (label, directory, glob) for count rows.
COUNT_SPECS: list[tuple[str, str, str]] = [
    ("Built-in tools", "tools", "*.py"),
    ("Gateway platforms", "gateway/platforms", "*.py"),
    ("Cron files", "cron", "*.py"),
    ("Agent internals", "agent", "*.py"),
]


def _resolve_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).resolve()
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if out:
            return Path(out).resolve()
    except Exception:
        pass
    # Fall back: assume this script lives at <root>/.cursor/skills/<name>/scripts/
    return Path(__file__).resolve().parents[4]


def _line_count(path: Path) -> int | None:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return None


def _count(root: Path, rel_dir: str, pattern: str) -> int:
    d = root / rel_dir
    if not d.is_dir():
        return 0
    return sum(1 for p in d.glob(pattern) if p.name != "__init__.py")


def _count_skills(root: Path) -> int:
    base = root / "skills"
    if not base.is_dir():
        return 0
    return sum(1 for _ in base.rglob("SKILL.md"))


def _count_plugins(root: Path) -> int:
    base = root / "plugins"
    if not base.is_dir():
        return 0
    return sum(1 for p in base.iterdir() if p.is_dir() and not p.name.startswith("__"))


def _count_tests(root: Path) -> int:
    base = root / "tests"
    if not base.is_dir():
        return 0
    return sum(1 for _ in base.rglob("test_*.py"))


def _top_level_dirs(root: Path) -> list[str]:
    skip = {".git", ".venv", "venv", "node_modules", "__pycache__", ".cursor"}
    dirs = [
        p.name
        for p in sorted(root.iterdir())
        if p.is_dir() and p.name not in skip and not p.name.startswith(".")
    ]
    return dirs


def build_digest(root: Path) -> str:
    now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = []
    add = lines.append

    add("# Hermes Agent — Architecture Map (generated)")
    add("")
    add(f"_Generated {now} by `.cursor/skills/hermes-repo-guide`. Re-run the")
    add("skill's `repo_map.py` to refresh. `AGENTS.md` remains authoritative._")
    add("")

    add("## Mental model")
    add("")
    add("`run_agent.py` runs the loop; `tools/` + `toolsets.py` decide what an")
    add("agent can do; `cli.py` / `gateway/` / `ui-tui/` decide how you reach it;")
    add("`plugins/` + `skills/` + profiles extend it without editing core.")
    add("")

    add("## At-a-glance counts")
    add("")
    add("| Thing | Count |")
    add("|---|---|")
    for label, rel_dir, pattern in COUNT_SPECS:
        add(f"| {label} | {_count(root, rel_dir, pattern)} |")
    add(f"| Skills (SKILL.md) | {_count_skills(root)} |")
    add(f"| Plugin directories | {_count_plugins(root)} |")
    add(f"| Test files (test_*.py) | {_count_tests(root)} |")
    add("")

    add("## Load-bearing entry points")
    add("")
    add("| File | Lines | Role |")
    add("|---|---|---|")
    for rel, role in ENTRY_POINTS:
        p = root / rel
        lc = _line_count(p)
        lc_s = f"{lc:,}" if lc is not None else "—"
        add(f"| `{rel}` | {lc_s} | {role} |")
    add("")

    add("## Top-level directories")
    add("")
    add(", ".join(f"`{d}`" for d in _top_level_dirs(root)))
    add("")

    add("## Where to start reading")
    add("")
    add("1. `AGENTS.md` (through \"AIAgent Class\")")
    add("2. `run_agent.py` → `run_conversation()` + `__init__` signature")
    add("3. `tools/registry.py` → `tools/todo_tool.py` (register pattern)")
    add("4. `model_tools.py` → `discover_builtin_tools()`, `handle_function_call()`")
    add("5. `toolsets.py` → `TOOLSETS` + `_HERMES_CORE_TOOLS`")
    add("6. `cli.py` → `HermesCLI.process_command()`")
    add("7. One subsystem: `gateway/`, `cron/`, `plugins/`, or kanban")
    add("")

    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate hermes-agent architecture digest.")
    ap.add_argument("--root", default=None, help="Repo root (default: git toplevel).")
    ap.add_argument("--print", action="store_true", help="Print to stdout instead of writing.")
    args = ap.parse_args()

    root = _resolve_root(args.root)
    digest = build_digest(root)

    if args.print:
        print(digest)
        return 0

    out = root / "docs" / "architecture-map.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(digest, encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
