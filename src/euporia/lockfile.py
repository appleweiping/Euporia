"""Provenance lockfile (`skills.lock.json`) compiler and cryptographic verifier.

Unifies local curated skills (pinned via deterministic Merkle `tree_sha256`) and
external third-party packs from `scripts/third-party.txt` (pinned via upstream
Git commit SHAs, sparse paths, and SPDX license isolation tiers).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

from .parser import SkillIR, discover_skills

UPSTREAM_LICENSE_METADATA: dict[str, tuple[str, str]] = {
    "anthropic-skills": ("Apache-2.0", "permissive"),
    "anthropic-document-skills": ("Proprietary-Source-Available", "source-available-external"),
    "claude-plugins-official": ("Apache-2.0", "permissive"),
    "superpowers": ("MIT", "permissive"),
    "context-engineering-kit": ("GPL-3.0-only", "copyleft-isolated"),
    "trailofbits-skills": ("CC-BY-SA-4.0", "copyleft-isolated"),
    "composio-skills": ("Apache-2.0-Declared", "permissive"),
    "ecc": ("MIT", "permissive"),
    "shadcn": ("MIT", "permissive"),
    "graphify": ("Apache-2.0", "permissive"),
    "inkos": ("AGPL-3.0-only", "copyleft-isolated"),
    "anbeime-skill": ("NOASSERTION", "unlicensed-external"),
    "colleague-skill": ("MIT", "permissive"),
    "darwin-skill": ("MIT", "permissive"),
    "gstack": ("MIT", "permissive"),
    "mattpocock-skills": ("MIT", "permissive"),
    "nuwa-skill": ("MIT", "permissive"),
    "huashu-design": ("MIT", "permissive"),
    "gsap-skills": ("MIT", "permissive"),
    "karpathy-guidelines": ("MIT", "permissive"),
    "understand-anything": ("MIT", "permissive"),
    "codegraph-skills": ("MIT", "permissive"),
    "presentation-as-code": ("MIT", "permissive"),
    "lark-cli-skills": ("MIT", "permissive"),
    "paper-orchestra": ("MIT", "permissive"),
    "frontend-slides": ("MIT", "permissive"),
    "beautiful-html-templates": ("MIT", "permissive"),
    "readme-blueprint-generator": ("MIT", "permissive"),
    "awesome-claude-code": ("CC-BY-NC-ND-4.0", "source-available-external"),
    "gmail-skill": ("MIT-Package-Declared", "permissive"),
}

COMMIT_SHA_RE_LEN = 40


@dataclass(frozen=True)
class UpstreamPin:
    name: str
    repo: str
    commit: str
    sparse_paths: list[str]
    license: str
    isolation_tier: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def parse_third_party_manifest(manifest_path: Path) -> list[UpstreamPin]:
    if not manifest_path.is_file():
        return []
    pins: list[UpstreamPin] = []
    for raw_line in manifest_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 4:
            raise ValueError(f"Malformed third-party manifest line: {raw_line!r}")
        name, repo, commit = parts[0], parts[1], parts[2]
        paths = parts[3:]
        spdx, tier = UPSTREAM_LICENSE_METADATA.get(name, ("NOASSERTION", "unlicensed-external"))
        pins.append(
            UpstreamPin(
                name=name,
                repo=repo,
                commit=commit,
                sparse_paths=paths,
                license=spdx,
                isolation_tier=tier,
            )
        )
    return sorted(pins, key=lambda p: p.name)


def _canonical_lock_seal(local_entries: list[dict], upstream_entries: list[dict]) -> str:
    canonical = json.dumps(
        {"local_skills": local_entries, "upstream_packs": upstream_entries},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def build_lockfile_payload(
    root: Path, skills: Sequence[SkillIR] | None = None
) -> dict[str, Any]:
    root = root.resolve()
    discovered = list(skills) if skills is not None else discover_skills(root)
    local_entries = [
        {
            "name": s.name,
            "collection": s.collection,
            "path": Path(s.path).parent.as_posix(),
            "manifest_path": s.manifest_path,
            "license": s.license or "Apache-2.0",
            "execution_mode": s.execution_mode,
            "tree_sha256": s.tree_sha256,
            "l0_tokens": s.l0_tokens,
            "l1_tokens": s.l1_tokens,
            "l2_tokens": s.l2_tokens,
        }
        for s in sorted(discovered, key=lambda item: item.name)
        if not s.parse_error and s.name
    ]

    manifest_path = root / "scripts" / "third-party.txt"
    upstream_pins = parse_third_party_manifest(manifest_path)
    upstream_entries = [pin.to_dict() for pin in upstream_pins]

    seal = _canonical_lock_seal(local_entries, upstream_entries)
    tier_counts: dict[str, int] = {}
    for entry in upstream_entries:
        tier = entry["isolation_tier"]
        tier_counts[tier] = tier_counts.get(tier, 0) + 1

    return {
        "schema_version": "1.0",
        "generator": "euporia",
        "lockfile_sha256": seal,
        "summary": {
            "local_skill_count": len(local_entries),
            "upstream_pack_count": len(upstream_entries),
            "upstream_isolation_tiers": dict(sorted(tier_counts.items())),
        },
        "local_skills": local_entries,
        "upstream_packs": upstream_entries,
    }


def write_lockfile(root: Path, lock_path: Path | None = None) -> tuple[Path, dict[str, Any]]:
    root = root.resolve()
    target = (lock_path or (root / "skills.lock.json")).resolve()
    payload = build_lockfile_payload(root)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return target, payload


def verify_lockfile(root: Path, lock_path: Path | None = None) -> list[str]:
    """Verify `skills.lock.json` against live `SkillIR` tree hashes and `third-party.txt`."""
    root = root.resolve()
    target = (lock_path or (root / "skills.lock.json")).resolve()
    if not target.is_file():
        return [f"missing lockfile: {target.name} (run 'euporia lock' to generate it)"]

    try:
        on_disk = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid JSON in {target.name}: {exc}"]

    expected = build_lockfile_payload(root)
    problems: list[str] = []

    recorded_seal = on_disk.get("lockfile_sha256", "")
    recomputed_disk_seal = _canonical_lock_seal(
        on_disk.get("local_skills", []), on_disk.get("upstream_packs", [])
    )
    if recorded_seal != recomputed_disk_seal:
        problems.append("lockfile_sha256 tamper seal does not match lockfile body")

    disk_local = {item["name"]: item for item in on_disk.get("local_skills", [])}
    exp_local = {item["name"]: item for item in expected["local_skills"]}

    for missing in sorted(set(exp_local) - set(disk_local)):
        problems.append(f"local skill '{missing}' is missing from {target.name}")
    for stale in sorted(set(disk_local) - set(exp_local)):
        problems.append(f"stale local skill '{stale}' remains in {target.name}")
    for name in sorted(set(exp_local) & set(disk_local)):
        if disk_local[name].get("tree_sha256") != exp_local[name]["tree_sha256"]:
            problems.append(
                f"tree_sha256 drift for local skill '{name}': "
                f"lock={disk_local[name].get('tree_sha256', '')[:12]} != "
                f"live={exp_local[name]['tree_sha256'][:12]}"
            )

    disk_up = {item["name"]: item for item in on_disk.get("upstream_packs", [])}
    exp_up = {item["name"]: item for item in expected["upstream_packs"]}
    if disk_up != exp_up:
        problems.append("upstream_packs in skills.lock.json differ from scripts/third-party.txt")

    for name, item in exp_up.items():
        commit = item["commit"]
        if len(commit) != COMMIT_SHA_RE_LEN or any(c not in "0123456789abcdef" for c in commit):
            problems.append(f"upstream pack '{name}' is not pinned to a full 40-char Git SHA: {commit!r}")

    third_party_dir = root / "third_party"
    if third_party_dir.is_dir():
        for name, item in exp_up.items():
            checkout = third_party_dir / name
            if (checkout / ".git").exists():
                res = subprocess.run(
                    ["git", "-C", str(checkout), "rev-parse", "HEAD"],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                head = res.stdout.strip()
                if res.returncode == 0 and head != item["commit"]:
                    problems.append(
                        f"materialized third_party/{name} HEAD ({head[:7]}) != pinned commit ({item['commit'][:7]})"
                    )

    return problems
