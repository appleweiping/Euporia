# Skill Index

Canonical routing index for the 9 first-party skills in **Euporia** (`Εὐπορία`), organized across six capability domains (`governance`, `engineering`, `workspace`, `connectors`, `media`, `personas`).

Coding and desktop agents can discover and rank these skills automatically via `python3 -m euporia route "<request>"` (or the `euporia_route` MCP tool), then load only the matched `SKILL.md` (`L1`) while keeping `references/` and `assets/` (`L2`) deferred until needed.

External third-party packs (30 commit-pinned repositories) are cataloged in [THIRD_PARTY_SKILLS.md](THIRD_PARTY_SKILLS.md) and verified against [`skills.lock.json`](skills.lock.json).

---

## Governance

### euporia-steward
- **What**: Validate `SKILL.md` contracts, run static supply-chain security and secret/path audits, verify `skills.lock.json` Merkle pins, inspect pairwise trigger collisions, materialize cross-agent symlinks/junctions, and stage execution receipts.
- **When**: Auditing a new or third-party skill pack, checking trigger overlap, syncing `skills.lock.json`, linking skills into Claude Code / Codex / Cursor / OpenCode / Gemini CLI, or staging a dry-run receipt.
- **Execution Mode**: `governance-gate`
- **Path**: [skills/governance/euporia-steward](skills/governance/euporia-steward)

---

## Engineering

### project-hardness
- **What**: Build a deterministic static codebase model under `<project>/.agent/` (`architecture.md`, `constraints.md`, `modules.json`) via the bundled zero-dependency AST/import analyzer (`scripts/hardness.py`), compute reverse blast radius, and harden vague prompts into concrete task specs.
- **When**: Entering an unfamiliar or multi-module repository, checking what downstream modules and tests break before refactoring, or turning an underspecified request into an actionable plan.
- **Execution Mode**: `dry-run-first`
- **Path**: [skills/engineering/project-hardness](skills/engineering/project-hardness)

### deepseek-mcp
- **What**: Zero-dependency local JSON-RPC 2.0 Stdio MCP sidecar server (`deepseek_mcp.py` and `deepseek_mcp.mjs`) exposing a bounded text-only `deepseek_chat` tool (supporting both newline-delimited and `Content-Length` MCP transports).
- **When**: Offloading batch summarization, translation, classification, or low-cost text drafting to DeepSeek inside Claude Code, Codex, Cursor, or OpenCode without switching the primary coding model or granting filesystem write tools.
- **Execution Mode**: `read-only-sidecar`
- **Path**: [skills/engineering/deepseek-mcp](skills/engineering/deepseek-mcp)

---

## Workspace

### workstation-maintenance
- **What**: Inventory local Windows drives, group candidate file moves into small approval batches (30-day age gate, 100 items per batch), relocate cluttered drive-root folders behind NTFS junctions, and write reversible rollback manifests while enforcing `config.json` `protected_roots`.
- **When**: Cleaning up cluttered Windows drives or Downloads folders, preparing or approving a staged file-move batch, or rolling back an earlier move.
- **Execution Mode**: `receipt-gated`
- **Path**: [skills/workspace/workstation-maintenance](skills/workspace/workstation-maintenance)

---

## Connectors

### communication-assistant
- **What**: Triage unread threads, summarize conversations in Chinese, draft replies, and stage SHA-256-sealed local outbox items (`scripts/outbox.js`, zero npm dependencies) across WeChat, WhatsApp, QQ, Feishu/Lark, and email under a strict prefill-first, approval-gated policy.
- **When**: Summarizing missed messages across chat apps, drafting or prefilling replies without sending, or holding sensitive replies in a local outbox until explicit approval.
- **Execution Mode**: `receipt-gated`
- **Path**: [skills/connectors/communication-assistant](skills/connectors/communication-assistant)

### feishu-bridge
- **What**: Route Feishu/Lark tasks to official `lark-cli` API commands and `lark-*` skills first, reserving logged-in browser automation strictly for web-only pages and interactive forms.
- **When**: Reading, summarizing, searching, creating, or updating Feishu/Lark documents, wikis, Drive files, Base/bitable tables, Sheets, messages, or forms.
- **Execution Mode**: `api-first-dry-run`
- **Path**: [skills/connectors/feishu-bridge](skills/connectors/feishu-bridge)

---

## Media

### literature-to-manga
- **What**: Inventory and rank candidate prose works (`scripts/inventory_books.py`, `extract_text.py`, `chunk_source.py`), then produce an adaptation brief, manga bible, page-by-page panel scripts, and a JSONL visual prompt pack.
- **When**: Adapting a novel, biography, or historical text archive into manga or comic storyboards, or selecting which book in a local archive best fits visual adaptation.
- **Execution Mode**: `artifact-pack`
- **Path**: [skills/media/literature-to-manga](skills/media/literature-to-manga)

### wechat-video-channel-publish
- **What**: Local Playwright CLI for WeChat Channels (微信视频号) supporting QR login, cookie validation, short-video upload, cover selection, long descriptions, scheduled publishing, and best-effort draft saving. Derived from MIT-licensed [puppyfront-web/social-publish-skills](https://github.com/puppyfront-web/social-publish-skills).
- **When**: Validating creator login state or uploading/scheduling short videos on WeChat Channels.
- **Execution Mode**: `receipt-gated`
- **Path**: [skills/media/wechat-video-channel-publish](skills/media/wechat-video-channel-publish)

---

## Personas

### lidang-perspective
- **What**: Explicit opt-in analytical persona distilled from Li Dang's public writing (5 mental models, 8 decision heuristics) for evaluating career, technical, education, and path-planning trade-offs in Chinese.
- **When**: Only when the user explicitly requests this perspective (`用立党的视角`, `立党会怎么看`, `lidang perspective`). Suppressed during ordinary engineering or communication routing.
- **Execution Mode**: `opt-in-persona`
- **Path**: [skills/personas/lidang-perspective](skills/personas/lidang-perspective)
