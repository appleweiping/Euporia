---
name: communication-assistant
description: >
  Triage unread messages, summarize threads in Chinese, draft replies, and stage
  tamper-sealed local outbox items across WeChat, WhatsApp, QQ, Feishu/Lark, and Gmail
  with a strict prefill-first, approval-gated policy. Use when coordinating multi-app
  message replies, summarizing missed chats, prefilling input boxes without sending, or
  holding drafts for explicit user confirmation.
license: Apache-2.0
compatibility: Node.js 18.3+ (standard library only; zero npm packages required)
execution_mode: receipt-gated
triggers:
  - triage unread WeChat WhatsApp QQ or email messages and draft replies
  - summarize missed chats in Chinese without sending
  - prefill reply into chat box and stage local outbox receipt
  - 汇总微信飞书未读消息并先存草稿不自动发送
negative_triggers:
  - upload or schedule videos on WeChat Channels 视频号
  - organize local Windows disk drives
---

# Communication Assistant

Coordinate multi-platform messaging across WeChat, WhatsApp, QQ, Feishu/Lark, and email
under a conservative **"draft or prefill first, never send without explicit approval"** contract.

## Defaults & Safety Invariants

- Summarize incoming threads clearly (sender, core request, deadline/urgency, hidden obligation, suggested reply).
- Never ask for, store, or inspect raw account passwords; rely on QR sessions, existing desktop/web sessions, or official OAuth/API CLIs.
- Store all outbox drafts and session metadata inside `$COMMUNICATION_ASSISTANT_HOME` (or `<skill>/.local/communication-assistant/` when unset, git-ignored).
- Every staged draft carries a `receiptSha256` seal over `(platform, target, targetId, message)`. [`scripts/outbox.js`](scripts/outbox.js) refuses to transition an item to `sent` until an explicit `approve` step has been recorded.

## Zero-Dependency Outbox CLI

```bash
node skills/connectors/communication-assistant/scripts/outbox.js paths
node skills/connectors/communication-assistant/scripts/outbox.js create \
  --platform wechat --target "Alice" --message "我晚点看下合同细节再回复你。" --context "contract follow-up"
node skills/connectors/communication-assistant/scripts/outbox.js list
node skills/connectors/communication-assistant/scripts/outbox.js approve --id "<outbox-id>" --note "Confirmed target and wording"
node skills/connectors/communication-assistant/scripts/outbox.js mark --id "<outbox-id>" --status sent
```

## Platform Adapter Routing

| Platform | Primary Adapter | Fallback | Boundary Note |
| --- | --- | --- | --- |
| Email | `gmail-skill` ([THIRD_PARTY_SKILLS.md](../../../THIRD_PARTY_SKILLS.md)) | Browser draft review | Prefer native Gmail drafts before generic outbox items. |
| Feishu / Lark | [`feishu-bridge`](../feishu-bridge) + `lark-im` | Logged-in browser automation | Official `lark-cli` API first; browser only for web-only forms. |
| WeChat | Local read/search adapter if configured | Desktop UI input prefill | No official personal user API; default to outbox or input prefill. |
| WhatsApp | Isolated QR session (`whatsapp-web.js` / WAHA) | Manual copy from outbox | Isolate browser profile under `.local/communication-assistant/sessions/`. |
| QQ | Official QQ Bot channel | Local outbox copy | Avoid fragile personal-client automation unless explicitly requested. |

## Reference Guides

- [`references/adapters.md`](references/adapters.md) — per-platform adapter setup and session isolation.
- [`references/outbox.md`](references/outbox.md) — outbox JSON schema, `receiptSha256` seal, and status transitions.
- [`references/safety.md`](references/safety.md) — live-account confirmation rules and privacy redlines.
