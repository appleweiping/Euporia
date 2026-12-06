---
name: project-hardness
description: >
  Build a deterministic, source-backed codebase topology and blast-radius model under
  `<project>/.agent/`, and harden vague change requests into concrete task specifications
  with candidate edit paths, downstream dependents, protected boundaries, and test commands.
  Use before editing an unfamiliar or multi-module repository, checking what breaks if a
  module changes, or turning an underspecified feature/refactor request into an auditable plan.
license: Apache-2.0
compatibility: Python 3.10+ (standard library only; runs on Linux, macOS, and Windows)
execution_mode: dry-run-first
triggers:
  - map unfamiliar codebase architecture before editing
  - check module blast radius and reverse dependents
  - harden vague requirement into concrete task spec
  - 评估修改波及面与模块依赖爆炸半径
  - 陌生大仓库改动前梳理架构边界与任务规格
negative_triggers:
  - clean up Windows disk drives or move Downloads folders
  - draft WeChat or Feishu chat replies
  - adapt novels into manga scripts
---

# Project Hardness

`project-hardness` builds a local, deterministic structural model of any codebase before an
agent touches source files. Everything runs offline through the bundled zero-dependency
Python script [`scripts/hardness.py`](scripts/hardness.py) and writes inspectable artifacts
under `<project>/.agent/` (git-ignored in target repositories).

## When to Invoke

1. **Entering an unfamiliar or large repository** — run `scan` first so you read a compact
   structural map instead of grepping blindly across hundreds of files.
2. **Changing a shared module or interface** — run `impact` to list direct and transitive
   reverse dependents plus affected test files.
3. **Receiving an underspecified or risky request** — run `harden` to produce a concrete
   task spec (`.agent/tasks/<slug>.md`) before writing code.

## Bundled CLI Commands

Run from any directory by pointing at [`scripts/hardness.py`](scripts/hardness.py):

```bash
# 1. Scan a repository and materialize <project>/.agent/{architecture.md,constraints.md,modules.json}
python3 skills/engineering/project-hardness/scripts/hardness.py scan /path/to/repo

# 2. Inspect reverse blast radius and affected tests for a module or file stem
python3 skills/engineering/project-hardness/scripts/hardness.py impact /path/to/repo router

# 3. Harden a vague request into a task specification before editing
python3 skills/engineering/project-hardness/scripts/hardness.py harden /path/to/repo \
  "add JSON export to the routing report without breaking CLI flags"
```

Pass `--json` to any subcommand when consuming structured output programmatically, or
`--no-write` on `scan` to inspect a read-only repository in memory.

## Generated `.agent/` Layout

| Artifact | Purpose |
| --- | --- |
| `.agent/architecture.md` | Language distribution, high-fan-in hub modules, and detected test commands |
| `.agent/constraints.md` | License, lockfile, and CI workflow boundaries that require explicit human review |
| `.agent/modules.json` | Static AST/import graph (`imports`, `dependents`, `symbols`, SHA-256 digests) |
| `.agent/tasks/<slug>.md` | Hardened task spec with edit paths, reverse blast radius, and verification plan |

## Hard Operating Rules

- Never follow symlinks escaping the target repository root (`hardness.py` enforces `follow_symlinks=False`).
- Do not modify files listed in `.agent/constraints.md` (`LICENSE`, `THIRD_PARTY_NOTICES`, lockfiles, CI workflows) unless the user explicitly requests that change.
- Always run the verification commands surfaced in `.agent/tasks/<slug>.md` before reporting completion.
