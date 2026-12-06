# Euporia Governance Workflow & MCP Tools

## 1. Supply-Chain & License Tiers

Every entry in `skills.lock.json` is assigned a deterministic license-isolation policy:

- `permissive`: Apache-2.0, MIT, BSD — eligible for local linking and adaptation (with upstream notices preserved).
- `copyleft-isolated`: GPL-3.0, AGPL-3.0, CC-BY-SA-4.0 — fetched only into git-ignored `third_party/` at pinned commits; never copied into Apache-2.0 source trees.
- `source-available-external`: Proprietary or source-available (`anthropic-document-skills`, CC BY-NC-ND) — external local checkout only, never redistributed.
- `unlicensed-external`: Upstream repository lacks an explicit `LICENSE` file — treated as all-rights-reserved and strictly isolated outside tracked commits.

## 2. Stdio MCP Server Tools (`python3 -m euporia mcp`)

| Tool Name | Purpose |
| --- | --- |
| `euporia_route` | Rank skills for a request with BM25F + negative-boundary margin and `L0/L1/L2` token profile |
| `euporia_inspect` | Inspect a single skill's `SkillIR`, Merkle tree digest, triggers, and execution mode |
| `euporia_audit` | Run static security, secret, workstation-path, and frontmatter checks |
| `euporia_lock_status` | Verify `skills.lock.json` against on-disk `H_tree` digests and `scripts/third-party.txt` |
| `euporia_stage_receipt` | Stage a tamper-sealed `planned` execution receipt before running side-effecting steps |
