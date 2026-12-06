"""Cross-agent canonical symlink and NTFS junction materializer (`Stage 4a`).

Links verified Euporia skills into Claude Code, Codex, Cursor, OpenCode, and
Gemini CLI directories without duplicating skill folders on disk.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

from .parser import SkillIR, discover_skills

AGENT_GLOBAL_DIRS: dict[str, tuple[str, ...]] = {
    "claude": (".claude", "skills"),
    "codex": (".codex", "skills"),
    "cursor": (".cursor", "skills"),
    "opencode": (".config", "opencode", "skills"),
    "gemini": (".gemini", "skills"),
}

AGENT_PROJECT_DIRS: dict[str, tuple[str, ...]] = {
    "claude": (".claude", "skills"),
    "codex": (".codex", "skills"),
    "cursor": (".cursor", "skills"),
    "opencode": (".opencode", "skills"),
    "gemini": (".gemini", "skills"),
}


@dataclass(frozen=True)
class LinkOperation:
    agent: str
    skill: str
    source: str
    destination: str
    status: str  # "planned" | "linked" | "already_linked" | "conflict" | "removed"
    detail: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def resolve_agent_dir(
    agent: str, *, project_root: Path | None = None, home_dir: Path | None = None
) -> Path:
    key = agent.casefold()
    if key not in AGENT_GLOBAL_DIRS:
        raise ValueError(
            f"Unsupported agent {agent!r}. Expected one of: {', '.join(sorted(AGENT_GLOBAL_DIRS))}"
        )
    if project_root is not None:
        return project_root.resolve().joinpath(*AGENT_PROJECT_DIRS[key])
    base = (home_dir or Path.home()).resolve()
    return base.joinpath(*AGENT_GLOBAL_DIRS[key])


def _create_directory_link(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        res = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(destination), str(source)],
            check=False,
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            destination.symlink_to(source, target_is_directory=True)
    else:
        destination.symlink_to(source, target_is_directory=True)


def link_skills(
    root: Path,
    *,
    agents: Sequence[str],
    skill_names: Sequence[str] = (),
    project_root: Path | None = None,
    home_dir: Path | None = None,
    dry_run: bool = False,
) -> list[LinkOperation]:
    root = root.resolve()
    all_skills = [s for s in discover_skills(root) if not s.parse_error and s.name]
    wanted = {n.casefold() for n in skill_names if n}
    selected = [
        s for s in all_skills if not wanted or s.name.casefold() in wanted
    ]

    operations: list[LinkOperation] = []
    for agent in agents:
        target_base = resolve_agent_dir(agent, project_root=project_root, home_dir=home_dir)
        for skill in selected:
            src_dir = (root / skill.manifest_path).parent.resolve()
            dst_dir = target_base / skill.name

            if dst_dir.is_symlink():
                try:
                    existing_target = dst_dir.resolve()
                except OSError:
                    existing_target = None
                if existing_target == src_dir:
                    operations.append(
                        LinkOperation(
                            agent=agent,
                            skill=skill.name,
                            source=str(src_dir),
                            destination=str(dst_dir),
                            status="already_linked",
                            detail="existing symlink already points to canonical skill folder",
                        )
                    )
                    continue
                operations.append(
                    LinkOperation(
                        agent=agent,
                        skill=skill.name,
                        source=str(src_dir),
                        destination=str(dst_dir),
                        status="conflict",
                        detail=f"destination already links elsewhere ({existing_target})",
                    )
                )
                continue

            if dst_dir.exists():
                operations.append(
                    LinkOperation(
                        agent=agent,
                        skill=skill.name,
                        source=str(src_dir),
                        destination=str(dst_dir),
                        status="conflict",
                        detail="non-link directory or file already exists at destination",
                    )
                )
                continue

            if dry_run:
                operations.append(
                    LinkOperation(
                        agent=agent,
                        skill=skill.name,
                        source=str(src_dir),
                        destination=str(dst_dir),
                        status="planned",
                        detail="dry-run: link would be created",
                    )
                )
            else:
                _create_directory_link(src_dir, dst_dir)
                operations.append(
                    LinkOperation(
                        agent=agent,
                        skill=skill.name,
                        source=str(src_dir),
                        destination=str(dst_dir),
                        status="linked",
                        detail="canonical directory link materialized",
                    )
                )
    return operations


def unlink_skills(
    root: Path,
    *,
    agents: Sequence[str],
    skill_names: Sequence[str] = (),
    project_root: Path | None = None,
    home_dir: Path | None = None,
) -> list[LinkOperation]:
    root = root.resolve()
    all_skills = [s for s in discover_skills(root) if not s.parse_error and s.name]
    wanted = {n.casefold() for n in skill_names if n}
    selected = [s for s in all_skills if not wanted or s.name.casefold() in wanted]

    ops: list[LinkOperation] = []
    for agent in agents:
        target_base = resolve_agent_dir(agent, project_root=project_root, home_dir=home_dir)
        for skill in selected:
            src_dir = (root / skill.manifest_path).parent.resolve()
            dst_dir = target_base / skill.name
            if dst_dir.is_symlink():
                try:
                    resolved = dst_dir.resolve()
                except OSError:
                    resolved = None
                if resolved == src_dir:
                    dst_dir.unlink()
                    ops.append(
                        LinkOperation(
                            agent=agent,
                            skill=skill.name,
                            source=str(src_dir),
                            destination=str(dst_dir),
                            status="removed",
                            detail="removed canonical skill link",
                        )
                    )
    return ops
