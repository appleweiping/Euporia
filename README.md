<div align="center">

# Euporia

**Supply-Chain Verified, Collision-Aware, Receipt-Gated Capability Runtime & Curated Skill Suite for AI Agents**

[**English**](README.md) · [**简体中文**](README.zh-CN.md) · [**Interactive Workbench**](https://appleweiping.github.io/Euporia/) · [**Skill Index**](SKILL-INDEX.md) · [**Pinned Upstream Catalog**](THIRD_PARTY_SKILLS.md) · [**Lockfile**](skills.lock.json)

</div>

---

Named after **Euporia** (*Εὐπορία*, literally *eu-poria* — *"abundant provision and clear passage"*), one of the Greek Horai and daughter of Zeus and Themis, opposing *Aporia* (*ἀπορία* — *"impasse, capability starvation, and routing deadlock"*), **Euporia** turns loose `SKILL.md` directories and third-party skill clones into a **deterministic, provenance-verified capability runtime and curated workflow suite** for **Claude Code**, **Codex**, **Cursor**, **OpenCode**, and **Gemini CLI**.

While the open `SKILL.md` convention makes task-level instructions portable across coding and desktop agents, unmanaged skill collections quickly hit three structural walls in real daily use: mutable upstream clones introduce unverified shell scripts and license mixing, overlapping skill descriptions hijack adjacent prompts while bloating context windows, and stateful workflows execute filesystem moves or message replies without dry-run staging or human approval receipts. **Euporia** supplies the missing governance middle-end alongside nine battle-tested first-party domain skills and thirty commit-pinned upstream skill packs — implemented entirely in the **Python 3.10+ standard library** with zero runtime package dependencies.

<div align="center">
  <img src="assets/euporia-framework.png" alt="Euporia Capability Governance Architecture" width="100%" />
</div>

---

## Table of Contents

- [Interactive Workbench & Guided CLI Walkthrough](#interactive-workbench--guided-cli-walkthrough)
- [Diagnosed Bottlenecks in Unmanaged Agent Skill Ecosystems](#diagnosed-bottlenecks-in-unmanaged-agent-skill-ecosystems)
- [Core Architecture: Three-Phase Capability Governance Runtime](#core-architecture-three-phase-capability-governance-runtime)
- [Comparison with Existing Agent Skill Frameworks](#comparison-with-existing-agent-skill-frameworks)
- [Empirical Evaluation & Context Compression Benchmarks](#empirical-evaluation--context-compression-benchmarks)
- [Curated First-Party Skill Suite (9 Skills Across 6 Domains)](#curated-first-party-skill-suite-9-skills-across-6-domains)
- [Pinned Upstream Ecosystem (30 External Packs)](#pinned-upstream-ecosystem-30-external-packs)
- [60-Second Quickstart](#60-second-quickstart)
- [Cross-Agent Linking & Native Stdio MCP Integration](#cross-agent-linking--native-stdio-mcp-integration)
- [Repository Layout](#repository-layout)
- [Quality Gates & Continuous Integration](#quality-gates--continuous-integration)
- [License](#license)

---

## Interactive Workbench & Guided CLI Walkthrough

Euporia ships both a calm, editorial browser workbench ([`site/index.html`](site/index.html)) and a one-command terminal walkthrough so you can inspect routing decisions, context-window savings, supply-chain boundaries, and approval-receipt state transitions before linking anything into your own agent setup:

```bash
# 1. Run the terminal guided walkthrough (inventory, live routing, sandbox receipt lifecycle)
PYTHONPATH=src python3 -m euporia demo

# 2. Launch the local interactive web workbench at http://127.0.0.1:8765/
PYTHONPATH=src python3 -m euporia studio --port 8765
```

Inside the **Interactive Workbench** (available in both Chinese and English):
- **Everyday Workflow Walkthrough**: Step through four concrete scenarios — tidying cluttered Windows drives behind junctions without breaking paths, summarizing WeChat and Feishu threads into a local outbox without auto-sending, mapping reverse blast radius before refactoring an unfamiliar repository, and auditing external community skills before linking. Stage, approve, apply, roll back, or simulate post-approval parameter tampering on live SHA-256 receipts.
- **Contrastive Intent Router Sandbox**: Enter any English or Chinese request (including ambiguous multi-tool tasks or out-of-scope distractions) to inspect real-time 5-field BM25F scores, negative-boundary penalties, runner-up margins, and exact `L0 / L1 / L2` token savings.
- **Skill Shelf & Multi-Agent Link Builder**: Filter all 9 curated local skills and 30 commit-pinned upstream packs, pick your client (`Claude Code`, `Codex`, `Cursor`, `OpenCode`, `Gemini CLI`) and OS (`macOS / Linux` or `Windows PowerShell`), and copy a non-destructive link command.

---

## Diagnosed Bottlenecks in Unmanaged Agent Skill Ecosystems

1. **Unverified Supply Chain & Privilege Escalation**:
   A skill pack is not passive prose — it combines natural-language instructions an agent trusts with executable scripts that inherit the user's local shell, browser cookies, and network credentials. Pulling upstream packs via unpinned `git clone` commands exposes workstations to silent upstream commit drift, unrestricted `allowed-tools: Bash(*)` wildcards, piped remote installers (`curl | sh`), hardcoded workstation path leaks, and incompatible GPL/AGPL or proprietary license mixing.
2. **Trigger Collision & Context Window Bloat**:
   Flat substring or bag-of-words description matching treats generic verbs (`book`, `design`, `test`, `wechat`) as sufficient activation signals. Overlapping skills hijack adjacent intents (for instance, routing a personal WeChat message summary to a WeChat Channels video uploader, or triggering an opinionated career persona on an ordinary engineering prompt), while eager skill loaders dump tens of thousands of lines of reference material into the prompt window.
3. **Receiptless Side-Effects**:
   Most stateful agent skills operate in a fire-and-forget loop: moving user files without reversible batch manifests, sending chat replies directly instead of holding prefill drafts, or editing shared modules in unfamiliar codebases without first computing reverse import blast radius.

---

## Core Architecture: Three-Phase Capability Governance Runtime

### Phase 1: Provenance Lock & Static Trust Gate (`PTG` — `parser.py`, `lockfile.py`, `security.py`)

- **Canonical `SkillIR` & Pointer Confinement**: Parses `SKILL.md` YAML frontmatter (scalars, folded/literal block scalars, inline and indented lists for `triggers`, `negative_triggers`, `execution_mode`, `license`, `compatibility`), validates `agents/openai.yaml` interface contracts, and resolves portable Windows/POSIX relative pointers while rejecting any symlink or `..` path that escapes the repository root.
- **Deterministic Merkle File-Tree Digest**: Every local skill directory is sealed into [`skills.lock.json`](skills.lock.json) via a deterministic hash over relative POSIX paths, executable modes, and file contents (excluding ephemeral runtime folders such as `.local/` or `node_modules/`):
  $$H_{\text{tree}}(s) = \operatorname{SHA256}\!\Big(\bigoplus_{f \in \mathcal{F}(s)} \big(\operatorname{posix}(f) \;\|\; \operatorname{mode}(f) \;\|\; \operatorname{SHA256}(\operatorname{bytes}(f))\big)\Big)$$
- **Static Capability & Secret/Path Auditor**: `euporia audit` inspects `SKILL.md` bodies, bundled scripts (`.py`, `.js`, `.mjs`, `.ts`, `.ps1`, `.sh`), and tracked files for guardrail-override directives, unrestricted `Bash(*)` frontmatter grants, remote shell pipes (`curl | sh`, `Invoke-Expression`), credential store reads (`~/.ssh/id_*`, `~/.aws/credentials`), API tokens (`sk-*`, `ghp_*`, `AKIA*`, PEM private keys), and hardcoded local drive paths.
- **Four-Tier SPDX License Isolation**: [`skills.lock.json`](skills.lock.json) pins all 30 external skill packs in [`scripts/third-party.txt`](scripts/third-party.txt) to full 40-character commit SHAs + sparse-checkout paths and classifies each under `permissive`, `copyleft-isolated`, `source-available-external`, or `unlicensed-external` so share-alike or proprietary packs are never vendored into Apache-2.0 source trees.

### Phase 2: Contrastive Margin Router & Tiered Context (`CMR` — `router.py`, `collision.py`)

- **5-Field BM25F with Bilingual Expansion & Negative Repulsion**: Incoming English and Chinese requests are tokenized into stemmed Latin terms, CJK bigrams, and weighted bilingual intent synonyms, then scored across five length-normalized fields (`name`, `triggers`, `description`, `headings`, `collection`) with stem-root polysemy corroboration $\kappa(q, s)$ and contrastive negative-trigger repulsion:
  $$S(q, s) = \kappa(q, s) \sum_{f \in \mathcal{C}} w_f \cdot \operatorname{BM25F}_f(q, s) + \lambda_{\text{phrase}} \Phi_{\text{phrase}}(q, s) - \gamma_{\text{neg}} \Psi_{\text{neg}}(q, s)$$
  Skills marked `opt-in-persona` (such as `lidang-perspective`) carry an explicit gating penalty unless addressed by name, preventing persona leakage into engineering or messaging tasks.
- **Discriminative Margin & Three-Way Calibration**: From ranked scores $S_{(1)} \ge S_{(2)}$, Euporia computes relative margin $\Delta(q) = \frac{S_{(1)} - S_{(2)}}{\max(S_{(1)}, \varepsilon)}$ and chooses among three calibrated actions:
  - `route` ($\Delta(q) \ge 0.20$ and $S_{(1)} \ge \tau_{\min}$): activate the single winning `L1` playbook;
  - `compose` ($\Delta(q) < 0.20$ and $S_{(2)} \ge \tau_{\min}$): co-load two complementary `L1` playbooks when a request spans adjacent domains;
  - `abstain` ($S_{(1)} < \tau_{\min}$): inject zero skill playbooks when a request falls outside the catalog's competence.
- **Pairwise Collision Matrix & Progressive `L0–L2` Slicing**: `euporia collisions` computes IDF-weighted Jaccard and cosine overlap $J_{\text{idf}}(s_i, s_j)$ across all skill pairs to catch trigger drift during authoring, while profiling three context tiers: `L0` routing cards (`name + description + triggers`), `L1` active `SKILL.md` playbooks (enforced `< 500` lines), and `L2` deferred `references/` and `assets/templates/`.

### Phase 3: Receipt-Gated Execution & Multi-Agent Runtime (`RGE` — `receipts.py`, `linker.py`, `mcp_server.py`)

- **Tamper-Sealed Transactional Receipts**: Side-effecting workflows follow an explicit state machine (`planned → approved → applied → rolled_back | canceled`) bound by a canonical SHA-256 plan seal over `(skill, action, target, summary, parameters)`. Both `ReceiptStore` (`src/euporia/receipts.py`) and skill-local ledgers (`communication-assistant/scripts/outbox.js`, `workstation-maintenance` batch manifests) refuse execution if a plan lacks human approval or if parameters were altered after approval.
- **Cross-Agent Canonical Linker**: `euporia link` materializes verified skill folders into Claude Code (`~/.claude/skills`), Codex (`~/.codex/skills`), Cursor (`~/.cursor/skills`), OpenCode (`~/.config/opencode/skills`), and Gemini CLI (`~/.gemini/skills`) — or project-scoped `.claude/skills` — via POSIX symlinks or Windows NTFS junctions without duplicating files.
- **Zero-Dependency JSON-RPC 2.0 Stdio MCP Server**: `euporia mcp` exposes `euporia_route`, `euporia_inspect`, `euporia_audit`, `euporia_lock_status`, and `euporia_stage_receipt` over auto-detected newline-delimited JSON-RPC 2.0 and `Content-Length` framed stdio transports.

---

## Comparison with Existing Agent Skill Frameworks

| Dimension | `anthropics/skills` | `obra/superpowers` | `garrytan/gstack` | Generic `skills` CLIs | **Euporia** |
| --- | --- | --- | --- | --- | --- |
| **Primary Focus** | Official reference skills & document packs | Disciplined TDD, debugging & review habits | Role-based startup product, QA & ship workflows | Git clone / symlink installer across agent folders | **End-to-end capability governance runtime + 9 domain skills + 30 pinned packs** |
| **Supply-Chain Pinning** | Single upstream repo | Single upstream repo | Single upstream repo | Mutable branch refs or flat lockfile | **Per-skill Merkle `tree_sha256` + 40-char upstream SHA + sparse-path lockfile** |
| **License Governance** | Mixed Apache-2.0 and source-available folders | Single MIT license | Single MIT license | Left to manual user inspection | **Automated 4-tier SPDX isolation (`permissive`, `copyleft`, `source-available`, `unlicensed`)** |
| **Intent Routing & Abstention** | Host LLM scans raw descriptions | Always-on process bootstrap + description scan | Explicit slash commands per role | Keyword search over registry titles | **5-field BM25F + bilingual synonyms + negative-trigger repulsion + calibrated abstention** |
| **Side-Effect Safety** | Prompt-level guidance | Process discipline & test gates | Interactive role review | Pre-install static scan in select CLIs | **SHA-256 tamper-sealed receipts (`planned -> approved -> applied -> rolled_back`)** |
| **Runtime Footprint** | Python / Node per skill | Shell / Markdown | TypeScript / Bun | Node.js or .NET SDK | **Zero-dependency Python 3.10+ stdlib engine + dual-framing Stdio MCP** |

---

## Empirical Evaluation & Context Compression Benchmarks

All numbers below are deterministic and reproducible in under one second via `PYTHONPATH=src python3 -m euporia eval` and `PYTHONPATH=src python3 -m euporia collisions` against [`evals/routing_benchmark.json`](evals/routing_benchmark.json):

| Metric | Flat Bag-of-Words Baseline | **Euporia (`PTG + CMR + RGE`)** | Notes |
| --- | ---: | ---: | --- |
| **Bilingual Positive Recall@1** (`27` English + Chinese prompts) | `74.1%` (`20 / 27`) | **`100.0%` (`27 / 27`)** | Covers all 9 skills across 6 capability domains |
| **Mean Top-1 Discriminative Margin $\bar{\Delta}$** | `0.440` | **`0.900`** | `2.05x` sharper separation against runner-up candidates |
| **Out-of-Scope Abstention Accuracy** (`8` unrelated technical/life prompts) | `0.0%` (`0 / 8`) | **`100.0%` (`8 / 8`)** | Suppresses single-verb polysemy traps (`book`, `design`, `test`) |
| **Opt-in Persona Isolation** (uninvited career/engineering queries) | Leaks persona skill | **Isolated (`0` uninvited fires)** | Persona activates only on explicit user invocation |
| **Pairwise Catalog Collision ($J_{\text{idf}} \ge 0.30$)** | Unmeasured | **`0` collisions** (max $J_{\text{idf}} = 0.045$) | Verified across all $\binom{9}{2} = 36$ skill pairs |
| **Adversarial Skill Hazard Recall** (`5` synthetic attack fixtures) | None | **`100.0%` (`5 / 5`)** | Catches prompt override, `Bash(*)`, `curl\|sh`, SSH harvest & API keys |
| **Typical Turn Context Cost (`L0` + active `L1`)** | `30,309` tokens (eager load) | **`2,855` tokens** (`90.6%` saved) | `10.62x` compression (`1,567` tok `L0` + `1,288` tok mean `L1`) |

---

## Curated First-Party Skill Suite (9 Skills Across 6 Domains)

Every folder under [`skills/`](skills) contains a validated `SKILL.md`, a concise `README.md` with runnable examples, and a standardized `agents/openai.yaml` contract. Full trigger rules live in [SKILL-INDEX.md](SKILL-INDEX.md).

| Domain | Skill | Capability Summary | Execution Mode | Runtime Needs |
| --- | --- | --- | --- | --- |
| `governance` | [euporia-steward](skills/governance/euporia-steward) | Self-hosting governance skill: validate manifests, run static security audits, verify `skills.lock.json`, inspect collisions, link across agents, and stage receipts | `governance-gate` | Python 3.10+ (stdlib) |
| `engineering` | [project-hardness](skills/engineering/project-hardness) | Parse Python AST, JS/TS, and PowerShell imports (`scripts/hardness.py`) into `<project>/.agent/`, compute reverse blast radius, and harden vague prompts into task specs | `dry-run-first` | Python 3.10+ (stdlib) |
| `engineering` | [deepseek-mcp](skills/engineering/deepseek-mcp) | Bounded read-only `deepseek_chat` Stdio MCP sidecar (`deepseek_mcp.py` & `deepseek_mcp.mjs`) for batch summarization, translation, and drafting | `read-only-sidecar` | Python 3.10+ or Node 18+, `DEEPSEEK_API_KEY` |
| `workspace` | [workstation-maintenance](skills/workspace/workstation-maintenance) | Inventory Windows drives, stage 100-item approval batches, move cluttered drive-root folders behind NTFS junctions, and roll moves back from manifests | `receipt-gated` | Windows, PowerShell 5.1+ |
| `connectors` | [communication-assistant](skills/connectors/communication-assistant) | Triage unread messages across WeChat, WhatsApp, QQ, Feishu, and Gmail; stage SHA-256-sealed drafts in zero-dep `scripts/outbox.js` and refuse send before approval | `receipt-gated` | Node.js 18.3+ (stdlib) |
| `connectors` | [feishu-bridge](skills/connectors/feishu-bridge) | Route Feishu/Lark Docs, Wiki, Drive, Base, Sheets, and IM tasks to official `lark-cli` API commands first, reserving browser automation for web-only forms | `api-first-dry-run` | `lark-cli` 1.0+ & `lark-*` skills |
| `media` | [literature-to-manga](skills/media/literature-to-manga) | Inventory and chunk prose archives (`inventory_books.py`, `extract_text.py`, `chunk_source.py`) into adaptation briefs, manga bibles, panel scripts, and JSONL prompts | `artifact-pack` | Python 3.10+ (`pypdf` optional for PDF) |
| `media` | [wechat-video-channel-publish](skills/media/wechat-video-channel-publish) | Local Playwright CLI for WeChat Channels (微信视频号): QR login, cookie check, video upload, cover, schedule, and draft saving (MIT-derived; see [License](#license)) | `receipt-gated` | Node.js 20+ & Playwright Chromium |
| `personas` | [lidang-perspective](skills/personas/lidang-perspective) | Explicit opt-in Chinese career and technical path-planning advisor built from Li Dang's public mental models and decision heuristics | `opt-in-persona` | Markdown only |

No tracked file hardcodes personal folder layouts. Machine-specific paths come strictly from git-ignored config files (`workstation-maintenance/config.json`) or documented environment variables (`COMMUNICATION_ASSISTANT_HOME`, `LARK_CLI`, `LITERATURE_BOOKS_DIR`, `SOCIAL_PUBLISH_DATA_DIR`, `EUPORIA_RECEIPTS_DIR`).

---

## Pinned Upstream Ecosystem (30 External Packs)

Unmodified third-party packs (`anthropics/skills`, `obra/superpowers`, `garrytan/gstack`, `trailofbits/skills`, `affaan-m/ECC`, `larksuite/cli`, `shadcn-ui/ui`, and 23 others) are fetched on demand via blob-less partial clones + sparse checkouts at exact 40-character commit SHAs into git-ignored `./third_party/`:

```bash
# Fetch specific pinned packs on macOS / Linux
scripts/fetch-third-party.sh superpowers gstack lark-cli-skills

# Or on Windows PowerShell
.\scripts\fetch-third-party.ps1 superpowers, gstack

# Verify local Merkle digests + upstream commit pins against skills.lock.json
PYTHONPATH=src python3 -m euporia lock --verify
```

Full provenance notes, commit selection methodology, and license classifications are documented in [THIRD_PARTY_SKILLS.md](THIRD_PARTY_SKILLS.md).

---

## 60-Second Quickstart

```bash
git clone https://github.com/appleweiping/Euporia.git
cd Euporia

# Optional editable CLI install (zero external dependencies)
pip install -e . --no-build-isolation

# Validate manifests, run static trust gates, and execute the evaluation benchmark
PYTHONPATH=src python3 -m euporia validate --strict
PYTHONPATH=src python3 -m euporia audit --strict
PYTHONPATH=src python3 -m euporia eval

# Route a natural-language request (English or Chinese)
PYTHONPATH=src python3 -m euporia route "check what modules break before editing router.py"
PYTHONPATH=src python3 -m euporia route "帮我看下微信和飞书未读消息，先拟好回复存草稿箱别发出去"
```

---

## Cross-Agent Linking & Native Stdio MCP Integration

### 1. Link Skills into Claude Code, Codex, Cursor, OpenCode, or Gemini CLI

```bash
# Preview non-destructive symlinks / junctions first (dry-run)
PYTHONPATH=src python3 -m euporia link --agent claude --agent codex --dry-run

# Materialize all 9 verified local skills into ~/.claude/skills and ~/.codex/skills
PYTHONPATH=src python3 -m euporia link --agent claude --agent codex

# Link a single skill into a project-local .cursor/skills directory
PYTHONPATH=src python3 -m euporia link --agent cursor --skill project-hardness --project /path/to/app
```

### 2. Attach Euporia's Governance Stdio MCP Server

Add to `.mcp.json` (Claude Code / Cursor) so your agent can call `euporia_route`, `euporia_inspect`, `euporia_audit`, `euporia_lock_status`, and `euporia_stage_receipt` directly:

```json
{
  "mcpServers": {
    "euporia": {
      "command": "python3",
      "args": ["-m", "euporia", "--root", "/absolute/path/to/Euporia", "mcp"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/Euporia/src"
      }
    }
  }
}
```

Or in `~/.codex/config.toml` for Codex:

```toml
[mcp_servers.euporia]
command = "python3"
args = ["-m", "euporia", "--root", "/absolute/path/to/Euporia", "mcp"]
env = { PYTHONPATH = "/absolute/path/to/Euporia/src" }
startup_timeout_sec = 10
tool_timeout_sec = 60
```

---

## Repository Layout

```text
Euporia/
├── src/euporia/                  # Zero-dependency Python 3.10+ capability governance runtime
│   ├── parser.py                 # Canonical SkillIR, YAML/pointer compiler & Merkle tree hasher
│   ├── lockfile.py               # skills.lock.json compiler, verifier & SPDX license isolation
│   ├── security.py               # Static prompt-injection, Bash(*), RCE pipe, secret & path gate
│   ├── router.py                 # 5-field BM25F + bilingual synonyms + negative-boundary router
│   ├── collision.py              # Pairwise IDF-Jaccard collision matrix & L0-L2 context profiler
│   ├── receipts.py               # Transactional SHA-256 dry-run -> approve -> rollback ledger
│   ├── linker.py                 # Symlink / NTFS junction materializer for 5 agent clients
│   ├── evals.py                  # Deterministic routing, abstention & adversarial benchmark runner
│   ├── mcp_server.py             # Dual-framing JSON-RPC 2.0 Stdio MCP server
│   └── cli.py                    # Unified `euporia` CLI, terminal walkthrough & studio server
├── skills/                       # 9 curated first-party skills across 6 domains
│   ├── governance/euporia-steward/
│   ├── engineering/{project-hardness,deepseek-mcp}/
│   ├── workspace/workstation-maintenance/
│   ├── connectors/{communication-assistant,feishu-bridge}/
│   ├── media/{literature-to-manga,wechat-video-channel-publish}/
│   └── personas/lidang-perspective/
├── site/                         # Standalone bilingual editorial web workbench (`euporia studio`)
├── evals/routing_benchmark.json  # Bilingual positive & negative-abstention benchmark suite
├── assets/euporia-framework.png  # White-background PTG -> CMR -> RGE architecture diagram
├── scripts/                      # Pinned upstream sparse-checkout fetchers (.sh & .ps1)
├── tools/                        # Markdown link + #anchor validator & compatibility CLI wrappers
├── tests/                        # Comprehensive unit & integration test suites
├── skills.lock.json              # Cryptographic Merkle + upstream commit lockfile
├── SKILL-INDEX.md                # Concise routing index for agents and contributors
└── THIRD_PARTY_SKILLS.md         # Provenance & license ledger for all 30 external skill packs
```

---

## Quality Gates & Continuous Integration

Every push and pull request runs cross-platform verification in [`.github/workflows/quality.yml`](.github/workflows/quality.yml) across Ubuntu (Python 3.12 + Node.js 22 + PowerShell) and Windows (`workstation-maintenance` PowerShell 5.1 self-tests):

```bash
PYTHONPATH=src python3 -m euporia validate --strict
PYTHONPATH=src python3 -m euporia audit --strict
PYTHONPATH=src python3 -m euporia lock --verify
PYTHONPATH=src python3 -m euporia collisions
PYTHONPATH=src python3 -m euporia eval
python3 tools/check_links.py
python3 -m unittest discover -s tests -p "test_*.py"
python3 -m unittest discover -s tools/tests -p "test_*.py"
```

---

## License

Apache-2.0 ([LICENSE](LICENSE)) covers the Euporia runtime, workbench, tooling, and all first-party skills except one adapted subfolder that retains its upstream MIT license:

- [`skills/media/wechat-video-channel-publish`](skills/media/wechat-video-channel-publish) is derived from the WeChat Channels module of [puppyfront-web/social-publish-skills](https://github.com/puppyfront-web/social-publish-skills) (`c8a46f6`, MIT). Its [LICENSE](skills/media/wechat-video-channel-publish/LICENSE) remains MIT, and [THIRD_PARTY_NOTICES.md](skills/media/wechat-video-channel-publish/THIRD_PARTY_NOTICES.md) documents file-level provenance alongside MIT notices for `puppeteer-extra` (`src/stealth.min.js`) and `dreammis/social-auto-upload`.

Unmodified third-party skills keep their respective upstream licenses and are never redistributed in this repository; see [THIRD_PARTY_SKILLS.md](THIRD_PARTY_SKILLS.md).
