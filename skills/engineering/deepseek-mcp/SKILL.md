---
name: deepseek-mcp
description: >
  Configure and run a zero-dependency local MCP sidecar server (`deepseek_chat`) in
  Node.js 18+ or Python 3.10+ so Claude Code, Codex, Cursor, or OpenCode can offload
  bounded summarization, translation, classification, or batch drafting to DeepSeek
  without switching the primary coding model or exposing filesystem write tools.
license: Apache-2.0
compatibility: Python 3.10+ or Node.js 18+ (standard library only; requires DEEPSEEK_API_KEY at call time)
execution_mode: read-only-sidecar
triggers:
  - configure DeepSeek as a sidecar MCP server inside Claude Code or Codex
  - offload batch summarization or translation to deepseek_chat tool
  - set up local stdio MCP bridge for DeepSeek API
  - 在 Codex 或 Claude Code 中挂载 DeepSeek 辅助模型 MCP
negative_triggers:
  - autonomous repository file editing or refactoring
  - triage WeChat or WhatsApp unread chat messages
---

# DeepSeek MCP Sidecar

`deepseek-mcp` exposes a single bounded text-only tool, `deepseek_chat`, over JSON-RPC 2.0
stdio so a primary coding agent (Claude Code, Codex, Cursor, OpenCode) can delegate high-volume
text chores (summarization, translation, classification, alternative phrasing) to DeepSeek
while keeping repository reads, edits, and shell execution strictly inside the primary agent.

Both implementations use only standard-library primitives:
- [`deepseek_mcp.py`](deepseek_mcp.py) — Python 3.10+ (`urllib.request`, auto-detects both newline-delimited MCP JSON-RPC and `Content-Length` framing).
- [`deepseek_mcp.mjs`](deepseek_mcp.mjs) — Node.js 18+ (built-in `fetch`).

## Security & Scope Boundaries

- **Read-only text sidecar**: `deepseek_chat` has zero filesystem, shell, or network-browsing tools. Never pass secrets, `.env` contents, or private keys in `prompt`.
- **Credential isolation**: `DEEPSEEK_API_KEY` is read strictly from the environment and is never logged or echoed in error payloads.
- **When NOT to invoke**: Do not route multi-file code edits, security audits, or tool-dependent debugging through `deepseek_chat`.

## Setup

### Claude Code / Cursor (`.mcp.json`)

```json
{
  "mcpServers": {
    "deepseek": {
      "command": "python3",
      "args": ["/absolute/path/to/skills/engineering/deepseek-mcp/deepseek_mcp.py"],
      "env": {
        "DEEPSEEK_MODEL": "deepseek-chat"
      }
    }
  }
}
```

### Codex (`~/.codex/config.toml`)

```toml
[mcp_servers.deepseek]
command = "node"
args = ["/absolute/path/to/skills/engineering/deepseek-mcp/deepseek_mcp.mjs"]
env_vars = ["DEEPSEEK_API_KEY", "DEEPSEEK_MODEL", "DEEPSEEK_BASE_URL"]
startup_timeout_sec = 10
tool_timeout_sec = 120
```

## Smoke Check (No API Key Required)

```bash
python3 skills/engineering/deepseek-mcp/deepseek_mcp.py --self-test
```
