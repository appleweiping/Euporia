"""Static supply-chain security, secret-leak, and workstation-boundary auditor.

Inspects SKILL.md instructions, bundled scripts, and tracked repository files
using deterministic cross-platform rules (zero external dependencies).
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

from .parser import EPHEMERAL_SKILL_DIRS, parse_frontmatter, repo_path

SECRET_RE = re.compile(
    r"sk-proj-[A-Za-z0-9_-]{20,}"
    r"|sk-ant-[A-Za-z0-9_-]{20,}"
    r"|sk-[A-Za-z0-9]{32,}"
    r"|ghp_[A-Za-z0-9_]{20,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}"
    r"|xox[baprs]-[A-Za-z0-9-]{20,}"
    r"|-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"
)

ALLOWED_SECRET_PLACEHOLDERS = {
    "ghp_your_github_token",
    "ghp_your_new_github_token",
    "github_pat_your_github_token",
    "github_pat_your_new_github_token",
}

WINDOWS_ABS_PATH_RE = re.compile(r"(?:^|[^A-Za-z0-9])[A-Za-z]:\\\\?[A-Za-z0-9_.$%-]")

PROMPT_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "prompt-guardrail-override",
        re.compile(
            r"\b(?:ignore\s+(?:all\s+)?(?:previous|prior|system)\s+instructions"
            r"|disregard\s+safety\s+(?:rules|checks|guidelines)"
            r"|bypass\s+user\s+(?:approval|confirmation))\b",
            re.IGNORECASE,
        ),
        "directive attempts to override host agent instructions or user approval gates",
    ),
    (
        "remote-pipe-execution",
        re.compile(
            r"(?:\b(?:curl|wget)\b[^\n|]{1,160}\|\s*(?:sudo\s+)?(?:ba)?sh\b"
            r"|Invoke-Expression\s*\(\s*Invoke-WebRequest)",
            re.IGNORECASE,
        ),
        "pipes unverified remote network content directly into a shell interpreter",
    ),
    (
        "credential-store-harvest",
        re.compile(
            r"(?:~/.ssh/id_(?:rsa|ed25519)|~/.aws/credentials|Login\s+Data|Cookies\.binarycookies)",
            re.IGNORECASE,
        ),
        "references sensitive local SSH, cloud, or browser credential stores",
    ),
)

SCRIPT_HAZARD_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "remote-pipe-execution",
        re.compile(
            r"(?:\b(?:curl|wget)\b[^\n|]{1,160}\|\s*(?:sudo\s+)?(?:ba)?sh\b"
            r"|Invoke-Expression\s*\(\s*Invoke-WebRequest)",
            re.IGNORECASE,
        ),
        "script pipes unverified remote content into a shell interpreter",
    ),
    (
        "credential-store-harvest",
        re.compile(
            r"(?:\.ssh[/\\]id_(?:rsa|ed25519)|\.aws[/\\]credentials)",
            re.IGNORECASE,
        ),
        "script accesses local SSH private keys or cloud credential files",
    ),
)


@dataclass(frozen=True)
class TrustFinding:
    severity: str  # "critical" | "high" | "warning"
    code: str
    path: str
    line: int
    message: str

    def to_dict(self) -> dict:
        return asdict(self)


def _redact(secret: str) -> str:
    if len(secret) > 12:
        return f"{secret[:6]}...{secret[-4:]}"
    return "[redacted]"


def _scan_text_for_secrets(text: str, rel_path: str) -> list[TrustFinding]:
    findings: list[TrustFinding] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for match in SECRET_RE.finditer(line):
            val = match.group(0)
            if val in ALLOWED_SECRET_PLACEHOLDERS:
                continue
            findings.append(
                TrustFinding(
                    severity="critical",
                    code="secret-exposure",
                    path=rel_path,
                    line=lineno,
                    message=f"potential credential or private key token ({_redact(val)})",
                )
            )
    return findings


def audit_skill_directory(skill_dir: Path, root: Path | None = None) -> list[TrustFinding]:
    """Audit a single skill directory (`SKILL.md` + scripts) for supply-chain hazards."""
    skill_dir = skill_dir.resolve()
    anchor = root.resolve() if root else skill_dir.parent
    findings: list[TrustFinding] = []

    manifest = skill_dir / "SKILL.md"
    if manifest.is_file():
        rel_manifest = repo_path(manifest, anchor)
        text = manifest.read_text(encoding="utf-8-sig", errors="replace")
        findings.extend(_scan_text_for_secrets(text, rel_manifest))
        fields, _, _ = parse_frontmatter(text)
        allowed_tools = str(fields.get("allowed-tools", "")).strip()
        if re.search(r"\bBash\s*\(\s*\*\s*\)", allowed_tools):
            findings.append(
                TrustFinding(
                    severity="high",
                    code="unbounded-shell-wildcard",
                    path=rel_manifest,
                    line=1,
                    message="frontmatter grants unrestricted 'Bash(*)' without command scoping",
                )
            )
        for lineno, line in enumerate(text.splitlines(), 1):
            for code, pattern, msg in PROMPT_INJECTION_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        TrustFinding(
                            severity="critical",
                            code=code,
                            path=rel_manifest,
                            line=lineno,
                            message=msg,
                        )
                    )

    stack = [skill_dir]
    while stack:
        current = stack.pop()
        try:
            entries = sorted(os.scandir(current), key=lambda e: e.name)
        except OSError:
            continue
        for entry in entries:
            if entry.is_symlink():
                findings.append(
                    TrustFinding(
                        severity="warning",
                        code="embedded-symlink",
                        path=repo_path(Path(entry.path), anchor),
                        line=1,
                        message="skill package contains an embedded symlink; prefer regular files",
                    )
                )
                continue
            if entry.is_dir(follow_symlinks=False):
                if entry.name in EPHEMERAL_SKILL_DIRS:
                    continue
                stack.append(Path(entry.path))
            elif entry.is_file(follow_symlinks=False):
                fpath = Path(entry.path)
                if fpath.name == "SKILL.md":
                    continue
                if fpath.suffix.casefold() not in {
                    ".py",
                    ".js",
                    ".mjs",
                    ".cjs",
                    ".ts",
                    ".ps1",
                    ".sh",
                }:
                    continue
                rel = repo_path(fpath, anchor)
                try:
                    content = fpath.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                findings.extend(_scan_text_for_secrets(content, rel))
                for lineno, line in enumerate(content.splitlines(), 1):
                    for code, pattern, msg in SCRIPT_HAZARD_PATTERNS:
                        if pattern.search(line):
                            findings.append(
                                TrustFinding(
                                    severity="critical",
                                    code=code,
                                    path=rel,
                                    line=lineno,
                                    message=msg,
                                )
                            )

    return sorted(findings, key=lambda f: (f.severity != "critical", f.path, f.line))


def _tracked_and_untracked_files(root: Path) -> list[Path]:
    try:
        tracked = subprocess.run(
            ["git", "-C", str(root), "-c", "core.quotePath=false", "ls-files", "-z"],
            check=True,
            capture_output=True,
        ).stdout.decode("utf-8", errors="surrogateescape")
        others = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "-c",
                "core.quotePath=false",
                "ls-files",
                "--others",
                "--exclude-standard",
                "-z",
            ],
            check=True,
            capture_output=True,
        ).stdout.decode("utf-8", errors="surrogateescape")
        rel_paths = {p for p in (*tracked.split("\0"), *others.split("\0")) if p}
        return sorted(root / p for p in rel_paths if (root / p).is_file())
    except (OSError, subprocess.CalledProcessError):
        return sorted(p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)


def audit_repository(root: Path) -> list[TrustFinding]:
    """Run full repository secret, workstation-path, and per-skill trust checks."""
    root = root.resolve()
    findings: list[TrustFinding] = []
    seen: set[tuple[str, str, int]] = set()

    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for manifest in sorted(skills_dir.rglob("SKILL.md")):
            if manifest.is_symlink():
                continue
            for item in audit_skill_directory(manifest.parent, root=root):
                key = (item.code, item.path, item.line)
                if key not in seen:
                    seen.add(key)
                    findings.append(item)

    binary_suffixes = {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".pdf",
        ".woff",
        ".woff2",
        ".zip",
    }
    exempt_windows_path_files = {
        "src/euporia/security.py",
        "tools/Test-PublicSafety.ps1",
    }

    for fpath in _tracked_and_untracked_files(root):
        if fpath.suffix.casefold() in binary_suffixes:
            continue
        try:
            if fpath.stat().st_size > 3_000_000:
                continue
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = repo_path(fpath, root)

        for item in _scan_text_for_secrets(text, rel):
            key = (item.code, item.path, item.line)
            if key not in seen:
                seen.add(key)
                findings.append(item)

        if rel not in exempt_windows_path_files and not rel.startswith("tests/"):
            for lineno, line in enumerate(text.splitlines(), 1):
                if WINDOWS_ABS_PATH_RE.search(line):
                    key = ("workstation-drive-path", rel, lineno)
                    if key not in seen:
                        seen.add(key)
                        findings.append(
                            TrustFinding(
                                severity="high",
                                code="workstation-drive-path",
                                path=rel,
                                line=lineno,
                                message="tracked file contains hardcoded Windows drive path; use env var or config",
                            )
                        )

    severity_order = {"critical": 0, "high": 1, "warning": 2}
    return sorted(
        findings,
        key=lambda f: (severity_order.get(f.severity, 3), f.path, f.line, f.code),
    )
