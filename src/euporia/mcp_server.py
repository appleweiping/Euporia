"""Zero-Dependency JSON-RPC 2.0 Stdio MCP Server for Euporia (`Stage 4b`).

Exposes deterministic capability governance tools (`euporia_route`,
`euporia_inspect`, `euporia_audit`, `euporia_lock_status`,
`euporia_stage_receipt`) over both newline-delimited JSON-RPC 2.0 and
Content-Length framed transports.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .lockfile import verify_lockfile
from .parser import discover_skills, repo_root, validate_skills
from .receipts import ReceiptStore
from .router import route_query
from .security import audit_repository

TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "euporia_route",
        "description": (
            "Route a natural-language user request across discovered Agent Skills using "
            "5-field BM25F + negative-boundary repulsion, returning selected skill(s), "
            "discriminative margin, and L0/L1/L2 progressive token savings."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural-language task or intent."},
                "limit": {"type": "integer", "default": 5},
                "collection": {"type": "string", "default": ""},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "euporia_inspect",
        "description": "Inspect a skill's canonical SkillIR, Merkle tree_sha256, triggers, and progressive context tiers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "skill_name": {"type": "string", "description": "Lowercase kebab-case skill name."}
            },
            "required": ["skill_name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "euporia_audit",
        "description": "Run deterministic manifest validation and static supply-chain security audit across the repository.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "euporia_lock_status",
        "description": "Verify skills.lock.json Merkle digests and pinned third-party commit SHAs.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "euporia_stage_receipt",
        "description": "Stage a tamper-evident planned dry-run execution receipt before performing side-effecting operations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "skill": {"type": "string"},
                "action": {"type": "string"},
                "target": {"type": "string"},
                "summary": {"type": "string"},
                "rollback_hint": {"type": "string", "default": ""},
            },
            "required": ["skill", "action", "target", "summary"],
            "additionalProperties": False,
        },
    },
]


def _read_rpc() -> tuple[dict[str, Any] | None, str]:
    while True:
        first = sys.stdin.buffer.readline()
        if not first:
            return None, "jsonl"
        stripped = first.strip()
        if not stripped:
            continue
        if stripped.startswith(b"{"):
            return json.loads(stripped.decode("utf-8")), "jsonl"

        headers: dict[str, str] = {}
        header_lines = [first]
        while True:
            line = sys.stdin.buffer.readline()
            if not line:
                return None, "framed"
            if line in (b"\r\n", b"\n"):
                break
            header_lines.append(line)
        for raw in header_lines:
            k, _, v = raw.decode("ascii", errors="ignore").partition(":")
            headers[k.lower()] = v.strip()
        length = int(headers.get("content-length", "0"))
        body = sys.stdin.buffer.read(length)
        return json.loads(body.decode("utf-8")), "framed"


def _write_rpc(payload: dict[str, Any], framing: str) -> None:
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if framing == "jsonl":
        sys.stdout.buffer.write(encoded + b"\n")
    else:
        sys.stdout.buffer.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii"))
        sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()


def _ok(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _err(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def handle_mcp_request(
    message: dict[str, Any], root: Path | None = None, receipts_dir: Path | None = None
) -> dict[str, Any] | None:
    resolved_root = repo_root(root)
    method = message.get("method")
    req_id = message.get("id")
    params = message.get("params") or {}

    if method == "initialize":
        return _ok(
            req_id,
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "euporia", "version": __version__},
            },
        )
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return _ok(req_id, {})
    if method == "tools/list":
        return _ok(req_id, {"tools": TOOLS_SPEC})
    if method != "tools/call":
        return _err(req_id, -32601, f"Unsupported method: {method}")

    name = params.get("name")
    args = params.get("arguments") or {}
    try:
        skills = discover_skills(resolved_root)
        if name == "euporia_route":
            decision = route_query(
                skills,
                str(args["query"]),
                limit=int(args.get("limit", 5)),
                collection=str(args.get("collection", "")),
            )
            text = json.dumps(decision.to_dict(), ensure_ascii=False, indent=2)
            return _ok(req_id, {"content": [{"type": "text", "text": text}]})

        if name == "euporia_inspect":
            wanted = str(args["skill_name"]).strip().casefold()
            match = next((s for s in skills if s.name.casefold() == wanted), None)
            if match is None:
                return _err(req_id, -32602, f"Skill not found: {wanted}")
            text = json.dumps(match.to_dict(), ensure_ascii=False, indent=2)
            return _ok(req_id, {"content": [{"type": "text", "text": text}]})

        if name == "euporia_audit":
            manifest_issues = validate_skills(skills, root=resolved_root)
            trust_findings = audit_repository(resolved_root)
            report = {
                "manifest_issue_count": len(manifest_issues),
                "trust_finding_count": len(trust_findings),
                "manifest_issues": [i.__dict__ for i in manifest_issues],
                "trust_findings": [f.to_dict() for f in trust_findings],
            }
            return _ok(
                req_id,
                {"content": [{"type": "text", "text": json.dumps(report, ensure_ascii=False, indent=2)}]},
            )

        if name == "euporia_lock_status":
            drift = verify_lockfile(resolved_root)
            report = {"verified": len(drift) == 0, "drift": drift}
            return _ok(
                req_id,
                {"content": [{"type": "text", "text": json.dumps(report, ensure_ascii=False, indent=2)}]},
            )

        if name == "euporia_stage_receipt":
            store = ReceiptStore(receipts_dir or (resolved_root / ".euporia" / "receipts"))
            rcpt = store.stage(
                skill=str(args["skill"]),
                action=str(args["action"]),
                target=str(args["target"]),
                summary=str(args["summary"]),
                rollback_hint=str(args.get("rollback_hint", "")),
            )
            return _ok(
                req_id,
                {"content": [{"type": "text", "text": json.dumps(rcpt.to_dict(), ensure_ascii=False, indent=2)}]},
            )

        return _err(req_id, -32601, f"Unknown tool: {name}")
    except Exception as exc:
        return _err(req_id, -32000, str(exc))


def serve_stdio(root: Path | None = None) -> int:
    while True:
        msg, framing = _read_rpc()
        if msg is None:
            return 0
        resp = handle_mcp_request(msg, root=root)
        if resp is not None:
            _write_rpc(resp, framing)
