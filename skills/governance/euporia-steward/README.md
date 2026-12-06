# euporia-steward

Self-hosting governance skill for **Euporia** (`Εὐπορία`): teaches Claude Code, Codex, Cursor, OpenCode, and Gemini CLI how to validate `SKILL.md` manifests, audit supply-chain risks, verify `skills.lock.json` Merkle pins, inspect trigger collisions, materialize cross-agent symlinks/junctions, and stage approval receipts.

Needs: Python 3.10+ (standard library only).

## Example

```bash
PYTHONPATH=src python3 -m euporia validate --strict
PYTHONPATH=src python3 -m euporia route "audit a third-party skill before linking it"
PYTHONPATH=src python3 -m euporia lock --verify
```
