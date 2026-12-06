---
name: euporia-steward
description: >
  Audit, route, lock, link, and stage approval receipts for Agent Skills across Claude Code,
  Codex, Cursor, OpenCode, and Gemini CLI using the local `euporia` runtime. Use when asked
  to inspect or validate `SKILL.md` manifests, check trigger collisions or context token
  budgets, verify `skills.lock.json` upstream pins and license boundaries, scan external
  skills for prompt-script escalation or secret leaks, link skills into agent directories,
  or create tamper-evident dry-run execution receipts.
license: Apache-2.0
compatibility: Python 3.10+ (standard library only; invokes `python3 -m euporia`)
execution_mode: governance-gate
triggers:
  - audit external SKILL.md security permissions and supply chain lockfile
  - route user intent across installed agent skills and check trigger collisions
  - link skills into Claude Code Codex Cursor OpenCode or Gemini CLI
  - stage dry-run approval receipt before side-effecting skill execution
  - 审计第三方 Agent Skill 权限安全锁文件与路由冲突并挂载技能
negative_triggers:
  - adapt prose novels into manga panel scripts
  - upload videos to WeChat Channels 视频号
---

# Euporia Steward

Use `euporia-steward` as the self-hosting governance layer for **Euporia** (`Εὐπορία`).
Before installing a third-party skill pack, editing `SKILL.md` descriptions, linking skills
into an agent's global folder, or executing a state-mutating workflow without its own receipt
ledger, run the deterministic `euporia` CLI (or call the `euporia` Stdio MCP tools).

## Core Governance Commands

Run from the repository root (`PYTHONPATH=src python3 -m euporia ...`, or `euporia ...` after editable install):

```bash
# 1. Validate SKILL.md contracts, openai.yaml parity, and progressive-disclosure budgets
PYTHONPATH=src python3 -m euporia validate --strict

# 2. Run static trust & supply-chain security scan (secrets, workstation paths, prompt/shell hazards)
PYTHONPATH=src python3 -m euporia audit --strict

# 3. Route a natural-language task with contrastive BM25F margin & L0/L1/L2 token breakdown
PYTHONPATH=src python3 -m euporia route "summarize unread Feishu docs and draft replies"

# 4. Inspect pairwise trigger collisions across all discovered skills
PYTHONPATH=src python3 -m euporia collisions

# 5. Compile or verify skills.lock.json (local Merkle tree digests + 30 pinned upstream commits)
PYTHONPATH=src python3 -m euporia lock --verify

# 6. Link verified skills into Claude Code, Codex, Cursor, OpenCode, or Gemini CLI (dry-run first)
PYTHONPATH=src python3 -m euporia link --agent claude --agent codex --dry-run

# 7. Stage and approve a tamper-sealed execution receipt
PYTHONPATH=src python3 -m euporia receipt stage --skill workstation-maintenance \
  --action "move-batch-004" --target "Downloads/*.zip -> Archive/2026" --summary "Move 18 archive files"
```

## Decision Protocol

1. **Before adding or updating any skill**: Run `validate --strict`, `audit --strict`, and `collisions`. If two skills exceed the collision threshold (`J_idf >= 0.30`), sharpen their `triggers` and `negative_triggers` before committing.
2. **Before fetching or linking third-party packs**: Verify `skills.lock.json` (`lock --verify`), inspect license isolation (`permissive` vs `copyleft-isolated` / `source-available-external`), and run `audit` against the downloaded directory.
3. **Before executing irreversible actions**: Ensure either a skill-native receipt (`outbox.js`, PowerShell batch manifest, `.agent/tasks/*.md`) or an `euporia receipt` record has been staged and explicitly approved by the user.

See [`references/governance-workflow.md`](references/governance-workflow.md) for MCP tool schemas and lockfile rules.
