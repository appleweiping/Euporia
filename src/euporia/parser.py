"""Canonical SkillIR compiler, frontmatter/pointer parser, and Merkle tree hasher.

Dependency-free Python 3.10+ implementation supporting:
- YAML frontmatter scalars, block scalars (`|`, `>`), inline lists, and indented lists
- Portable Windows/POSIX relative pointer files (`../foo/SKILL.md`, with or without UTF-8 BOM)
- Progressive context footprint profiling (`L0` routing card, `L1` playbook, `L2` deferred assets)
- Deterministic file-tree Merkle SHA-256 digests (`tree_sha256`)
- Optional `agents/openai.yaml` interface contract parity validation
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Sequence

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FIELD_RE = re.compile(r"^([A-Za-z0-9_-]+):(?:[ \t]*(.*))?$")
POINTER_RE = re.compile(r"^(?:\.\.?[/\\])+.*SKILL\.md$", re.IGNORECASE)
BLOCK_SCALAR_RE = re.compile(r"^([|>])(?:[+-]?[1-9]|[1-9][+-]?)?$")
HEADING_RE = re.compile(r"^#{1,4}\s+(.+?)\s*$")
LATIN_WORD_RE = re.compile(r"[A-Za-z0-9_./-]+")
CJK_CHAR_RE = re.compile(r"[\u3400-\u9fff]")

EPHEMERAL_SKILL_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    ".local",
    ".wiki-tmp",
    "dist",
    ".pytest_cache",
}


@dataclass(frozen=True)
class SkillIR:
    path: str
    manifest_path: str
    collection: str
    name: str
    description: str
    compatibility: str
    license: str = ""
    execution_mode: str = "standard"
    allowed_tools: str = ""
    triggers: tuple[str, ...] = ()
    negative_triggers: tuple[str, ...] = ()
    headings: tuple[str, ...] = ()
    has_openai_yaml: bool = False
    implicit_invocation: bool = True
    replacement_characters: int = 0
    line_count: int = 0
    l0_tokens: int = 0
    l1_tokens: int = 0
    l2_tokens: int = 0
    l2_file_count: int = 0
    bundled_scripts: tuple[str, ...] = ()
    tree_sha256: str = ""
    pointer: bool = False
    parse_error: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["triggers"] = list(self.triggers)
        payload["negative_triggers"] = list(self.negative_triggers)
        payload["headings"] = list(self.headings)
        payload["bundled_scripts"] = list(self.bundled_scripts)
        return payload


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    path: str
    message: str


def repo_root(value: str | Path | None = None) -> Path:
    if value:
        return Path(value).resolve()
    return Path(__file__).resolve().parents[2]


def repo_path(path: Path, root: Path) -> str:
    absolute = path.absolute()
    try:
        return absolute.relative_to(root.resolve()).as_posix()
    except ValueError:
        return absolute.as_posix()


def estimate_tokens(text: str) -> int:
    if not text.strip():
        return 0
    latin_words = len(LATIN_WORD_RE.findall(text))
    cjk_chars = len(CJK_CHAR_RE.findall(text))
    punctuation = max(0, len(text) // 40)
    return max(1, math.ceil(latin_words * 1.3 + cjk_chars * 1.45 + punctuation))


def _decode_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            decoded = json.loads(value)
            return decoded if isinstance(decoded, str) else str(decoded)
        except json.JSONDecodeError:
            return value[1:-1]
    for index, character in enumerate(value):
        if character == "#" and (index == 0 or value[index - 1].isspace()):
            value = value[:index].rstrip()
            break
    if value.casefold() in {"null", "~"}:
        return ""
    return value


def _decode_inline_list(raw: str) -> list[str]:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return []
    return [item for part in inner.split(",") if (item := _decode_scalar(part))]


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str, str]:
    """Return `(fields, body_markdown, parse_error)`."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0] != "---":
        return {}, "", "missing YAML frontmatter"

    end: int | None = None
    in_block = False
    for idx in range(1, len(lines)):
        line = lines[idx]
        if in_block:
            if line and not line[0].isspace():
                in_block = False
            else:
                continue
        if line == "---":
            end = idx
            break
        match = FIELD_RE.match(line)
        if match and BLOCK_SCALAR_RE.fullmatch((match.group(2) or "").strip()):
            in_block = True

    if end is None:
        return {}, "", "unterminated YAML frontmatter"

    fields: dict[str, Any] = {}
    frontmatter = lines[1:end]
    body = "\n".join(lines[end + 1 :])

    index = 0
    while index < len(frontmatter):
        line = frontmatter[index]
        match = FIELD_RE.match(line)
        if not match:
            index += 1
            continue
        key, raw_value = match.group(1), (match.group(2) or "").strip()
        block_scalar = BLOCK_SCALAR_RE.fullmatch(raw_value)
        if block_scalar:
            block: list[str] = []
            index += 1
            while index < len(frontmatter):
                candidate = frontmatter[index]
                if candidate and not candidate[0].isspace():
                    break
                block.append(candidate.strip())
                index += 1
            separator = "\n" if block_scalar.group(1) == "|" else " "
            fields[key] = separator.join(part for part in block if part).strip()
            continue

        if raw_value.startswith("[") and raw_value.endswith("]"):
            fields[key] = _decode_inline_list(raw_value)
            index += 1
            continue

        if raw_value == "":
            items: list[str] = []
            nested_kv: dict[str, str] = {}
            lookahead = index + 1
            while lookahead < len(frontmatter):
                cand = frontmatter[lookahead]
                if not cand.strip():
                    lookahead += 1
                    continue
                if not cand[0].isspace():
                    break
                stripped = cand.strip()
                if stripped.startswith("- "):
                    items.append(_decode_scalar(stripped[2:]))
                elif ":" in stripped:
                    nk, _, nv = stripped.partition(":")
                    nested_kv[nk.strip()] = _decode_scalar(nv)
                lookahead += 1
            if items:
                fields[key] = [x for x in items if x]
                index = lookahead
                continue
            if nested_kv:
                fields[key] = nested_kv
                index = lookahead
                continue

        fields[key] = _decode_scalar(raw_value)
        index += 1

    return fields, body, ""


def _resolve_manifest(source: Path, root: Path) -> tuple[Path, str]:
    try:
        source.resolve().relative_to(root.resolve())
    except ValueError:
        return source, "manifest path escapes repository root"
    except (OSError, RuntimeError) as exc:
        return source, f"cannot resolve manifest: {exc}"
    try:
        text = source.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        return source, f"cannot read manifest: {exc}"
    decoded = text.lstrip("\ufeff")
    pointer = decoded.strip()
    if decoded.startswith("---") or not POINTER_RE.fullmatch(pointer):
        return source, ""
    try:
        target = (source.parent / pointer.replace("\\", "/")).resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        return source, f"cannot resolve pointer target: {exc}"
    try:
        target.relative_to(root.resolve())
    except ValueError:
        return source, "pointer target escapes repository root"
    if not target.is_file():
        return source, f"pointer target does not exist: {repo_path(target, root)}"
    return target, ""


def _parse_openai_yaml(skill_dir: Path) -> tuple[bool, bool, list[str]]:
    yaml_path = skill_dir / "agents" / "openai.yaml"
    if not yaml_path.is_file():
        return False, True, []
    try:
        raw = yaml_path.read_text(encoding="utf-8")
    except OSError as exc:
        return True, True, [f"cannot read agents/openai.yaml: {exc}"]

    errors: list[str] = []
    if "interface:" not in raw:
        errors.append("agents/openai.yaml should declare an 'interface:' section")
    for required in ("display_name:", "short_description:", "default_prompt:"):
        if required not in raw:
            errors.append(f"agents/openai.yaml missing '{required[:-1]}'")
    implicit = True
    m = re.search(r"allow_implicit_invocation:\s*(true|false)", raw, re.IGNORECASE)
    if m:
        implicit = m.group(1).casefold() == "true"
    return True, implicit, errors


def compute_skill_tree_profile(skill_dir: Path) -> tuple[str, int, int, list[str]]:
    """Return `(tree_sha256, l2_tokens, l2_file_count, bundled_scripts)`."""
    records: list[bytes] = []
    l2_tokens = 0
    l2_file_count = 0
    scripts: list[str] = []

    stack = [skill_dir]
    files: list[Path] = []
    while stack:
        current = stack.pop()
        try:
            entries = sorted(os.scandir(current), key=lambda e: e.name)
        except OSError:
            continue
        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir(follow_symlinks=False):
                if entry.name in EPHEMERAL_SKILL_DIRS:
                    continue
                stack.append(Path(entry.path))
            elif entry.is_file(follow_symlinks=False):
                files.append(Path(entry.path))

    for file_path in sorted(files):
        rel = file_path.relative_to(skill_dir).as_posix()
        try:
            data = file_path.read_bytes()
        except OSError:
            continue
        file_hash = hashlib.sha256(data).hexdigest()
        mode = "exec" if os.access(file_path, os.X_OK) else "file"
        records.append(f"{rel}\0{mode}\0{file_hash}\n".encode("utf-8"))

        if rel != "SKILL.md":
            l2_file_count += 1
            if file_path.suffix.casefold() in {".md", ".txt", ".jsonl", ".json", ".yaml", ".yml"}:
                l2_tokens += estimate_tokens(data.decode("utf-8", errors="ignore"))
        if file_path.suffix.casefold() in {".py", ".js", ".mjs", ".cjs", ".ts", ".ps1", ".sh"}:
            scripts.append(rel)

    tree_digest = hashlib.sha256(b"".join(records)).hexdigest()
    return tree_digest, l2_tokens, l2_file_count, scripts


def _as_str_tuple(value: Any) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(x).strip() for x in value if str(x).strip())
    if isinstance(value, str) and value.strip():
        return (value.strip(),)
    return ()


def read_skill(source: Path, root: Path) -> SkillIR:
    manifest, pointer_error = _resolve_manifest(source, root)
    pointer = source.is_symlink()
    if not pointer_error:
        try:
            pointer = pointer or manifest.resolve() != source.resolve()
        except (OSError, RuntimeError):
            pointer = True
    relative = repo_path(source, root)
    parts = Path(relative).parts
    collection = parts[1] if len(parts) > 2 and parts[0] == "skills" else ""
    if pointer_error:
        return SkillIR(
            path=relative,
            manifest_path=relative,
            collection=collection,
            name="",
            description="",
            compatibility="",
            pointer=pointer,
            parse_error=pointer_error,
        )
    try:
        raw = manifest.read_bytes()
    except OSError as exc:
        return SkillIR(
            path=relative,
            manifest_path=repo_path(manifest, root),
            collection=collection,
            name="",
            description="",
            compatibility="",
            pointer=pointer,
            parse_error=str(exc),
        )
    try:
        text = raw.decode("utf-8-sig")
        replacement_characters = 0
    except UnicodeDecodeError:
        text = raw.decode("utf-8-sig", errors="replace")
        replacement_characters = text.count("\ufffd")

    fields, body, parse_error = parse_frontmatter(text)
    name = str(fields.get("name", "")).strip() if isinstance(fields.get("name", ""), str) else ""
    description = (
        str(fields.get("description", "")).strip()
        if isinstance(fields.get("description", ""), str)
        else ""
    )
    compatibility = (
        str(fields.get("compatibility", "")).strip()
        if isinstance(fields.get("compatibility", ""), str)
        else ""
    )
    license_name = (
        str(fields.get("license", "")).strip()
        if isinstance(fields.get("license", ""), str)
        else ""
    )
    execution_mode = (
        str(fields.get("execution_mode", "standard")).strip()
        if isinstance(fields.get("execution_mode", "standard"), str)
        else "standard"
    )
    allowed_tools = (
        str(fields.get("allowed-tools", "")).strip()
        if isinstance(fields.get("allowed-tools", ""), str)
        else ""
    )
    triggers = _as_str_tuple(fields.get("triggers"))
    negative_triggers = _as_str_tuple(fields.get("negative_triggers"))

    headings = tuple(
        m.group(1).strip()
        for line in body.splitlines()
        if (m := HEADING_RE.match(line))
    )

    skill_dir = manifest.parent
    has_openai, implicit_inv, _ = _parse_openai_yaml(skill_dir)
    tree_sha, l2_tokens, l2_files, scripts = compute_skill_tree_profile(skill_dir)

    l0_text = " ".join([name, description, *triggers])
    l0_tokens = estimate_tokens(l0_text)
    l1_tokens = estimate_tokens(text)

    return SkillIR(
        path=relative,
        manifest_path=repo_path(manifest, root),
        collection=collection,
        name=name,
        description=description,
        compatibility=compatibility,
        license=license_name,
        execution_mode=execution_mode or "standard",
        allowed_tools=allowed_tools,
        triggers=triggers,
        negative_triggers=negative_triggers,
        headings=headings,
        has_openai_yaml=has_openai,
        implicit_invocation=implicit_inv,
        replacement_characters=replacement_characters,
        line_count=len(text.splitlines()),
        l0_tokens=l0_tokens,
        l1_tokens=l1_tokens,
        l2_tokens=l2_tokens,
        l2_file_count=l2_files,
        bundled_scripts=tuple(scripts),
        tree_sha256=tree_sha,
        pointer=pointer,
        parse_error=parse_error,
    )


def discover_skills(root: Path) -> list[SkillIR]:
    root = root.resolve()
    skills_root = root / "skills"
    if not skills_root.is_dir():
        raise FileNotFoundError(f"missing skills directory: {skills_root}")
    return [read_skill(path, root) for path in sorted(skills_root.rglob("SKILL.md"))]


def validate_skills(skills: Sequence[SkillIR], root: Path | None = None) -> list[Issue]:
    issues: list[Issue] = []
    by_name: dict[str, list[SkillIR]] = defaultdict(list)

    for skill in skills:
        if skill.replacement_characters:
            issues.append(
                Issue(
                    "warning",
                    "encoding",
                    skill.path,
                    f"manifest contains {skill.replacement_characters} invalid UTF-8 replacement character(s)",
                )
            )
        if skill.parse_error:
            issues.append(Issue("error", "frontmatter", skill.path, skill.parse_error))
            continue
        if not skill.name:
            issues.append(
                Issue("error", "name-missing", skill.path, "required name is empty")
            )
        else:
            by_name[skill.name.casefold()].append(skill)
            if len(skill.name) > 64:
                issues.append(
                    Issue("warning", "name-length", skill.path, "name exceeds 64 characters")
                )
            if not NAME_RE.fullmatch(skill.name):
                issues.append(
                    Issue(
                        "warning",
                        "name-format",
                        skill.path,
                        "name is not lowercase kebab-case",
                    )
                )
            folder = Path(skill.path).parent.name
            if not skill.pointer and skill.name != folder:
                issues.append(
                    Issue(
                        "warning",
                        "name-folder",
                        skill.path,
                        f"name '{skill.name}' does not match folder '{folder}'",
                    )
                )
            elif skill.pointer and skill.name != folder:
                # Preserve strict compatibility warning behavior on non-matching alias folder
                issues.append(
                    Issue(
                        "warning",
                        "name-folder",
                        skill.path,
                        f"name '{skill.name}' does not match folder '{folder}'",
                    )
                )

        if not skill.description:
            issues.append(
                Issue(
                    "error",
                    "description-missing",
                    skill.path,
                    "required description is empty",
                )
            )
        elif len(skill.description) > 1024:
            issues.append(
                Issue(
                    "warning",
                    "description-length",
                    skill.path,
                    "description exceeds 1024 characters",
                )
            )
        if len(skill.compatibility) > 500:
            issues.append(
                Issue(
                    "warning",
                    "compatibility-length",
                    skill.path,
                    "compatibility exceeds 500 characters",
                )
            )
        if skill.line_count > 500:
            issues.append(
                Issue(
                    "warning",
                    "progressive-disclosure",
                    skill.path,
                    f"manifest has {skill.line_count} lines (recommended maximum: 500)",
                )
            )
        if root is not None and not skill.pointer:
            skill_dir = (root / skill.manifest_path).parent
            _, _, yaml_errs = _parse_openai_yaml(skill_dir)
            for err in yaml_errs:
                issues.append(Issue("warning", "openai-yaml-schema", skill.path, err))

    for name, duplicates in by_name.items():
        if len(duplicates) < 2:
            continue
        paths = ", ".join(item.path for item in duplicates)
        for item in duplicates:
            issues.append(
                Issue(
                    "warning",
                    "duplicate-name",
                    item.path,
                    f"name '{name}' is also used by: {paths}",
                )
            )
    return sorted(
        issues, key=lambda item: (item.severity != "error", item.path, item.code)
    )
