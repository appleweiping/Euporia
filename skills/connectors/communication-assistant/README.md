# communication-assistant

Approval-gated router and zero-dependency local outbox for messaging chores across WeChat, WhatsApp, QQ, Feishu/Lark, and Gmail.

It summarizes unread threads, drafts replies into a local SHA-256-sealed outbox, and enforces a strict **"prefill or draft first, never send without approval"** workflow. Platform-specific delivery delegates to [`feishu-bridge`](../feishu-bridge) + `lark-*` skills for Feishu, `gmail-skill` for Gmail (see [THIRD_PARTY_SKILLS.md](../../../THIRD_PARTY_SKILLS.md)), or local browser/desktop prefill adapters.

Needs: Node.js 18.3+ (standard library only; no `npm install` needed). Runtime files live under `$COMMUNICATION_ASSISTANT_HOME`, or `.local/communication-assistant/` inside this folder when unset.

## Example

```bash
node scripts/outbox.js paths
node scripts/outbox.js create --platform wechat --target "Alice" --message "我晚点回复你。" --context "reply to unread message"
node scripts/outbox.js list
```
