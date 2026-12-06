"""Transactional Dry-Run & Approval-Receipt Envelope (`Stage 3`).

Provides a tamper-evident state machine for side-effecting agent actions:
  `planned` (dry-run staged) -> `approved` (human confirmation) -> `applied` -> `rolled_back` | `canceled`

Every receipt seals `(skill, action, target, summary, parameters)` with SHA-256
so an agent cannot mutate parameters between human approval and execution.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SAFE_RECEIPT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
VALID_STATES = {"planned", "approved", "applied", "rolled_back", "canceled"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_plan_seal(
    skill: str, action: str, target: str, summary: str, parameters: dict[str, Any]
) -> str:
    canonical = json.dumps(
        {
            "skill": skill,
            "action": action,
            "target": target,
            "summary": summary,
            "parameters": parameters,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


@dataclass
class ExecutionReceipt:
    receipt_id: str
    skill: str
    action: str
    target: str
    summary: str
    parameters: dict[str, Any] = field(default_factory=dict)
    rollback_hint: str = ""
    status: str = "planned"
    plan_sha256: str = ""
    approval_note: str = ""
    created_at: str = ""
    updated_at: str = ""
    history: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ReceiptStore:
    def __init__(self, root: Path | None = None) -> None:
        env_dir = os.environ.get("EUPORIA_RECEIPTS_DIR")
        if root is not None:
            self.base_dir = Path(root).resolve()
        elif env_dir:
            self.base_dir = Path(env_dir).resolve()
        else:
            self.base_dir = (Path.cwd() / ".euporia" / "receipts").resolve()

    def _ensure_dir(self) -> Path:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        return self.base_dir

    def _receipt_path(self, receipt_id: str) -> Path:
        clean = str(receipt_id or "").strip()
        if not SAFE_RECEIPT_ID_RE.fullmatch(clean):
            raise ValueError(f"Invalid receipt_id: {receipt_id!r}")
        return self._ensure_dir() / f"{clean}.json"

    def _write(self, receipt: ExecutionReceipt) -> ExecutionReceipt:
        path = self._receipt_path(receipt.receipt_id)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(receipt.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        tmp.replace(path)
        return receipt

    def load(self, receipt_id: str) -> ExecutionReceipt:
        path = self._receipt_path(receipt_id)
        if not path.is_file():
            raise FileNotFoundError(f"Receipt not found: {receipt_id}")
        raw = json.loads(path.read_text(encoding="utf-8"))
        receipt = ExecutionReceipt(**raw)
        expected = compute_plan_seal(
            receipt.skill,
            receipt.action,
            receipt.target,
            receipt.summary,
            receipt.parameters,
        )
        if receipt.plan_sha256 != expected:
            raise RuntimeError(
                f"Plan tamper check failed for receipt {receipt_id}: "
                "parameters or target modified after staging."
            )
        return receipt

    def stage(
        self,
        *,
        skill: str,
        action: str,
        target: str,
        summary: str,
        parameters: dict[str, Any] | None = None,
        rollback_hint: str = "",
        receipt_id: str = "",
    ) -> ExecutionReceipt:
        params = dict(parameters or {})
        now = _utc_now()
        stamp = now.replace("-", "").replace(":", "").replace("T", "-").rstrip("Z")
        rid = receipt_id or f"rcpt-{stamp}-{secrets.token_hex(3)}"
        seal = compute_plan_seal(skill, action, target, summary, params)
        receipt = ExecutionReceipt(
            receipt_id=rid,
            skill=skill,
            action=action,
            target=target,
            summary=summary,
            parameters=params,
            rollback_hint=rollback_hint,
            status="planned",
            plan_sha256=seal,
            created_at=now,
            updated_at=now,
            history=[{"at": now, "status": "planned", "note": "Dry-run plan staged"}],
        )
        return self._write(receipt)

    def approve(self, receipt_id: str, note: str = "Approved by user") -> ExecutionReceipt:
        receipt = self.load(receipt_id)
        if receipt.status not in {"planned", "approved"}:
            raise RuntimeError(
                f"Cannot approve receipt {receipt_id} from status '{receipt.status}'."
            )
        now = _utc_now()
        receipt.status = "approved"
        receipt.approval_note = note
        receipt.updated_at = now
        receipt.history.append({"at": now, "status": "approved", "note": note})
        return self._write(receipt)

    def apply(self, receipt_id: str, note: str = "Execution completed") -> ExecutionReceipt:
        receipt = self.load(receipt_id)
        if receipt.status != "approved":
            raise RuntimeError(
                f"Refusing to apply receipt {receipt_id}: status is '{receipt.status}', "
                "explicit 'approved' state is required first."
            )
        now = _utc_now()
        receipt.status = "applied"
        receipt.updated_at = now
        receipt.history.append({"at": now, "status": "applied", "note": note})
        return self._write(receipt)

    def rollback(self, receipt_id: str, note: str = "Rolled back to prior state") -> ExecutionReceipt:
        receipt = self.load(receipt_id)
        if receipt.status != "applied":
            raise RuntimeError(
                f"Cannot roll back receipt {receipt_id}: status is '{receipt.status}' (must be 'applied')."
            )
        now = _utc_now()
        receipt.status = "rolled_back"
        receipt.updated_at = now
        receipt.history.append({"at": now, "status": "rolled_back", "note": note})
        return self._write(receipt)

    def cancel(self, receipt_id: str, note: str = "Canceled before apply") -> ExecutionReceipt:
        receipt = self.load(receipt_id)
        if receipt.status == "applied":
            raise RuntimeError(
                f"Receipt {receipt_id} is already applied; use 'rollback' instead of 'cancel'."
            )
        now = _utc_now()
        receipt.status = "canceled"
        receipt.updated_at = now
        receipt.history.append({"at": now, "status": "canceled", "note": note})
        return self._write(receipt)

    def list_receipts(self, status: str = "") -> list[ExecutionReceipt]:
        if not self.base_dir.is_dir():
            return []
        items: list[ExecutionReceipt] = []
        for path in sorted(self.base_dir.glob("*.json")):
            raw = json.loads(path.read_text(encoding="utf-8"))
            rcpt = ExecutionReceipt(**raw)
            if not status or rcpt.status == status:
                items.append(rcpt)
        items.sort(key=lambda r: r.created_at, reverse=True)
        return items
