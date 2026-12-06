#!/usr/bin/env python3
"""Self-contained static codebase topology, blast-radius, and task-spec hardener.

Builds a deterministic, source-backed `.agent/` model for any local repository
using only the Python 3.10+ standard library:
  - `scan`: map languages, entrypoints, static import graph, test suites, and protected files
  - `impact`: compute direct & transitive reverse dependents + affected tests for a module
  - `harden`: turn a vague natural-language request into an actionable task specification
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import sys
from collections import Counter, deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence

IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "venv",
    ".venv",
    "env",
    "dist",
    "build",
    "out",
    "target",
    "third_party",
    ".agent",
    ".euporia",
    ".local",
    ".wiki-tmp",
}

LANGUAGE_BY_SUFFIX = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".jsx": "javascript",
    ".ps1": "powershell",
    ".sh": "shell",
    ".go": "go",
    ".rs": "rust",
}

JS_IMPORT_RE = re.compile(
    r"""(?:import\s+(?:[^'"]+?\s+from\s+)?|export\s+[^'"]+?\s+from\s+|require\(\s*)['"]([^'"]+)['"]"""
)
PS_SOURCE_RE = re.compile(
    r"""\.\s+(?:\(Join-Path\s+\$PSScriptRoot\s+['"]([^'"]+)['"]\)|['"]\$PSScriptRoot[\\/]([^'"]+)['"])""",
    re.IGNORECASE,
)
TOKEN_RE = re.compile(r"[a-z0-9]+|[\u3400-\u9fff]+", re.IGNORECASE)

PROTECTED_PATTERNS = (
    "LICENSE",
    "THIRD_PARTY_NOTICES",
    ".github/workflows/",
    "skills.lock.json",
    "package-lock.json",
    "Cargo.lock",
)


@dataclass
class ModuleNode:
    path: str
    language: str
    lines: int
    sha256: str
    symbols: list[str] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    dependents: list[str] = field(default_factory=list)
    is_test: bool = False
    is_protected: bool = False


def _posix_rel(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _is_test_path(rel_path: str) -> bool:
    lower = rel_path.casefold()
    name = Path(lower).name
    return (
        "/tests/" in f"/{lower}"
        or "/test/" in f"/{lower}"
        or name.startswith("test_")
        or name.startswith("test-")
        or name.endswith("_test.py")
        or name.endswith(".test.ts")
        or name.endswith(".test.js")
        or name.endswith(".spec.ts")
        or name.endswith(".spec.js")
    )


def _is_protected_path(rel_path: str) -> bool:
    return any(
        rel_path == pat or rel_path.startswith(pat) or Path(rel_path).name.startswith(pat)
        for pat in PROTECTED_PATTERNS
    )


def _walk_files(root: Path) -> list[Path]:
    collected: list[Path] = []
    stack = [root]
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
                if entry.name in IGNORED_DIRS:
                    continue
                stack.append(Path(entry.path))
            elif entry.is_file(follow_symlinks=False):
                collected.append(Path(entry.path))
    return sorted(collected)


def _python_symbols_and_imports(text: str) -> tuple[list[str], list[tuple[int, str]]]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return [], []
    symbols: list[str] = []
    raw_imports: list[tuple[int, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not node.name.startswith("_"):
                symbols.append(node.name)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                raw_imports.append((0, alias.name))
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            raw_imports.append((node.level or 0, module))
            for alias in node.names:
                if alias.name != "*":
                    sub = f"{module}.{alias.name}" if module else alias.name
                    raw_imports.append((node.level or 0, sub))
    return symbols[:25], raw_imports


def _build_python_index(rel_paths: Iterable[str]) -> dict[str, str]:
    index: dict[str, str] = {}
    for rel in rel_paths:
        if not rel.endswith(".py"):
            continue
        candidates = [rel[:-3]]
        if rel.startswith("src/"):
            candidates.append(rel[4:-3])
        for candidate in candidates:
            dotted = candidate.replace("/", ".")
            if dotted.endswith(".__init__"):
                index[dotted[: -len(".__init__")]] = rel
            index[dotted] = rel
    return index


def _resolve_js_import(importer: str, spec: str, known: set[str]) -> str | None:
    if not spec.startswith("."):
        return None
    base = Path(importer).parent / spec
    normalized = os.path.normpath(base.as_posix()).replace("\\", "/")
    for suffix in ("", ".ts", ".tsx", ".js", ".mjs", ".cjs", "/index.ts", "/index.js"):
        candidate = f"{normalized}{suffix}"
        if candidate in known:
            return candidate
    return None


def _detect_test_commands(root: Path, files: Sequence[str]) -> list[str]:
    commands: list[str] = []
    file_set = set(files)
    if any(_is_test_path(f) and f.endswith(".py") for f in files):
        if "tests" in {Path(f).parts[0] for f in files if "/" in f}:
            commands.append('python3 -m unittest discover -s tests -p "test_*.py"')
        if any(f.startswith("tools/tests/") for f in files):
            commands.append('python3 -m unittest discover -s tools/tests -p "test_*.py"')
    if "package.json" in file_set:
        try:
            pkg = json.loads((root / "package.json").read_text(encoding="utf-8"))
            if "test" in (pkg.get("scripts") or {}):
                commands.append("npm test")
        except (OSError, json.JSONDecodeError):
            pass
    for rel in files:
        if rel.endswith(".ps1") and Path(rel).name.startswith("Test-"):
            commands.append(f"pwsh -File ./{rel}")
    return commands[:6]


def scan_project(root: Path) -> dict:
    root = root.resolve()
    all_files = _walk_files(root)
    rel_all = [_posix_rel(p, root) for p in all_files]
    known_set = set(rel_all)
    py_index = _build_python_index(rel_all)

    modules: dict[str, ModuleNode] = {}
    protected_files = sorted(rel for rel in rel_all if _is_protected_path(rel))
    language_counts: Counter[str] = Counter()

    for abs_path, rel in zip(all_files, rel_all):
        lang = LANGUAGE_BY_SUFFIX.get(abs_path.suffix.casefold())
        if not lang:
            continue
        try:
            raw = abs_path.read_bytes()
        except OSError:
            continue
        if len(raw) > 2_000_000:
            continue
        text = raw.decode("utf-8", errors="replace")
        digest = hashlib.sha256(raw).hexdigest()[:16]
        lines = len(text.splitlines())
        language_counts[lang] += 1

        symbols: list[str] = []
        resolved_imports: set[str] = set()

        if lang == "python":
            symbols, py_imports = _python_symbols_and_imports(text)
            importer_parts = Path(rel).parent.parts
            if importer_parts and importer_parts[0] == "src":
                importer_parts = importer_parts[1:]
            for level, mod in py_imports:
                if level > 0:
                    anchor = list(importer_parts[: max(0, len(importer_parts) - (level - 1))])
                    dotted = ".".join([*anchor, *([mod] if mod else [])])
                else:
                    dotted = mod
                while dotted:
                    if dotted in py_index and py_index[dotted] != rel:
                        resolved_imports.add(py_index[dotted])
                        break
                    if "." not in dotted:
                        break
                    dotted = dotted.rsplit(".", 1)[0]
        elif lang in {"javascript", "typescript"}:
            for match in JS_IMPORT_RE.finditer(text):
                target = _resolve_js_import(rel, match.group(1), known_set)
                if target and target != rel:
                    resolved_imports.add(target)
        elif lang == "powershell":
            for match in PS_SOURCE_RE.finditer(text):
                name = (match.group(1) or match.group(2) or "").replace("\\", "/")
                candidate = os.path.normpath((Path(rel).parent / name).as_posix()).replace(
                    "\\", "/"
                )
                if candidate in known_set and candidate != rel:
                    resolved_imports.add(candidate)

        modules[rel] = ModuleNode(
            path=rel,
            language=lang,
            lines=lines,
            sha256=digest,
            symbols=symbols,
            imports=sorted(resolved_imports),
            is_test=_is_test_path(rel),
            is_protected=_is_protected_path(rel),
        )

    for src_path, node in modules.items():
        for dst_path in node.imports:
            if dst_path in modules:
                modules[dst_path].dependents.append(src_path)
    for node in modules.values():
        node.dependents.sort()

    hubs = sorted(
        modules.values(),
        key=lambda m: (-len(m.dependents), -len(m.imports), m.path),
    )[:10]

    return {
        "schema_version": "1.0",
        "project_name": root.name,
        "scanned_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_files": len(rel_all),
        "code_modules": len(modules),
        "languages": dict(language_counts.most_common()),
        "protected_boundaries": protected_files,
        "test_commands": _detect_test_commands(root, rel_all),
        "top_hubs": [
            {
                "path": h.path,
                "dependents_count": len(h.dependents),
                "imports_count": len(h.imports),
                "lines": h.lines,
            }
            for h in hubs
        ],
        "modules": {k: asdict(v) for k, v in sorted(modules.items())},
    }


def write_agent_layer(root: Path, model: dict, out_dir: Path | None = None) -> Path:
    agent_dir = (out_dir or (root / ".agent")).resolve()
    (agent_dir / "tasks").mkdir(parents=True, exist_ok=True)
    (agent_dir / "modules.json").write_text(
        json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    arch_lines = [
        f"# Architecture Map: {model['project_name']}",
        "",
        f"- Scanned modules: `{model['code_modules']}` across `{model['total_files']}` tracked/local files",
        f"- Languages: "
        + (", ".join(f"`{k}` ({v})" for k, v in model["languages"].items()) or "`none`"),
        "",
        "## High-Impact Hub Modules (Highest Reverse Blast Radius)",
        "",
        "| Module | Reverse Dependents | Outgoing Imports | Lines |",
        "| --- | ---: | ---: | ---: |",
    ]
    for hub in model["top_hubs"]:
        arch_lines.append(
            f"| `{hub['path']}` | {hub['dependents_count']} | {hub['imports_count']} | {hub['lines']} |"
        )
    arch_lines.extend(["", "## Detected Verification Commands", ""])
    for cmd in model["test_commands"] or ["(none detected — define explicit checks before editing)"]:
        arch_lines.append(f"- `{cmd}`")
    (agent_dir / "architecture.md").write_text("\n".join(arch_lines) + "\n", encoding="utf-8")

    const_lines = [
        f"# Editing Boundaries & Constraints: {model['project_name']}",
        "",
        "## Do-Not-Modify / Review-Required Files",
        "",
    ]
    for item in model["protected_boundaries"] or ["(no protected lock/license files detected)"]:
        const_lines.append(f"- `{item}`")
    const_lines.extend(
        [
            "",
            "## Operating Rules",
            "",
            "1. Run `impact` on any hub module before changing its public signature.",
            "2. Preserve third-party notices, license headers, and lockfile integrity.",
            "3. Execute detected test commands before and after applying edits.",
        ]
    )
    (agent_dir / "constraints.md").write_text("\n".join(const_lines) + "\n", encoding="utf-8")
    return agent_dir


def compute_impact(model: dict, query: str) -> dict:
    modules: dict[str, dict] = model["modules"]
    q_norm = query.strip().replace("\\", "/").casefold()
    matched = [
        path
        for path, info in modules.items()
        if q_norm == path.casefold()
        or path.casefold().endswith(f"/{q_norm}")
        or Path(path).stem.casefold() == q_norm
        or q_norm in path.casefold()
    ]
    if not matched:
        return {
            "query": query,
            "matched_modules": [],
            "direct_dependents": [],
            "transitive_dependents": [],
            "affected_tests": [],
            "risk_level": "unknown",
        }

    seeds = matched[:3]
    direct: set[str] = set()
    visited: set[str] = set(seeds)
    queue: deque[tuple[str, int]] = deque((s, 0) for s in seeds)
    transitive: set[str] = set()

    while queue:
        current, depth = queue.popleft()
        for dep in modules.get(current, {}).get("dependents", []):
            if depth == 0:
                direct.add(dep)
            if dep not in visited:
                visited.add(dep)
                transitive.add(dep)
                queue.append((dep, depth + 1))

    affected_tests = sorted(
        path for path in (set(seeds) | transitive) if modules.get(path, {}).get("is_test")
    )
    touches_protected = any(
        path in model.get("protected_boundaries", []) for path in seeds
    )
    fanout = len(transitive)
    if touches_protected or fanout >= 8:
        risk = "high"
    elif fanout >= 3:
        risk = "moderate"
    else:
        risk = "low"

    return {
        "query": query,
        "matched_modules": seeds,
        "direct_dependents": sorted(direct),
        "transitive_dependents": sorted(transitive),
        "affected_tests": affected_tests,
        "risk_level": risk,
    }


def _slugify(text: str) -> str:
    tokens = [t.casefold() for t in re.findall(r"[a-zA-Z0-9]+", text)]
    if tokens:
        return "-".join(tokens[:6])[:48]
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
    return f"task-{digest}"


def harden_requirement(
    root: Path, model: dict, requirement: str, task_id: str = "", out_dir: Path | None = None
) -> tuple[Path, dict]:
    tokens = {t.casefold() for t in TOKEN_RE.findall(requirement) if len(t) >= 2}
    scored: list[tuple[int, str]] = []
    for path, info in model["modules"].items():
        haystack = " ".join([path, *info.get("symbols", [])]).casefold()
        hay_tokens = {t.casefold() for t in TOKEN_RE.findall(haystack)}
        overlap = len(tokens & hay_tokens)
        substring_hits = sum(1 for tok in tokens if len(tok) >= 4 and tok in haystack)
        score = overlap * 5 + substring_hits * 2
        if score > 0 and not info.get("is_test"):
            scored.append((score, path))
    scored.sort(key=lambda item: (-item[0], item[1]))
    candidates = [path for _, path in scored[:5]]
    if not candidates:
        candidates = [h["path"] for h in model["top_hubs"][:3]]

    combined_dependents: set[str] = set()
    combined_tests: set[str] = set()
    highest_risk = "low"
    risk_rank = {"low": 1, "moderate": 2, "high": 3}
    for cand in candidates:
        imp = compute_impact(model, cand)
        combined_dependents.update(imp["transitive_dependents"])
        combined_tests.update(imp["affected_tests"])
        if risk_rank.get(imp["risk_level"], 0) > risk_rank[highest_risk]:
            highest_risk = imp["risk_level"]

    slug = task_id or _slugify(requirement)
    agent_dir = write_agent_layer(root, model, out_dir=out_dir)
    task_path = agent_dir / "tasks" / f"{slug}.md"

    spec = {
        "task_id": slug,
        "requirement": requirement,
        "risk_level": highest_risk,
        "candidate_edit_paths": candidates,
        "blast_radius_dependents": sorted(combined_dependents),
        "affected_tests": sorted(combined_tests),
        "protected_boundaries": model["protected_boundaries"],
        "verification_commands": model["test_commands"],
    }

    md = [
        f"# Hardened Task Spec: `{slug}`",
        "",
        "## 1. Clarified Objective",
        "",
        f"> {requirement.strip()}",
        "",
        f"- **Estimated Blast-Radius Risk**: `{highest_risk}`",
        f"- **Transitive Dependent Modules**: `{len(combined_dependents)}`",
        "",
        "## 2. Candidate Edit Paths",
        "",
        *([f"- `{p}`" for p in candidates] or ["- `(inspect repository entrypoints first)`"]),
        "",
        "## 3. Reverse Blast Radius (Downstream Dependents)",
        "",
        *(
            [f"- `{p}`" for p in sorted(combined_dependents)[:15]]
            or ["- No downstream static dependents detected."]
        ),
        "",
        "## 4. Protected Boundaries (Do Not Modify Without Explicit Approval)",
        "",
        *(
            [f"- `{p}`" for p in model["protected_boundaries"][:10]]
            or ["- None flagged."]
        ),
        "",
        "## 5. Verification & Acceptance Plan",
        "",
        *(
            [f"- Run impacted test module: `{t}`" for t in sorted(combined_tests)[:8]]
            + [f"- Execute suite: `{c}`" for c in model["test_commands"]]
            or ["- Add focused regression test covering changed behavior before merging."]
        ),
    ]
    task_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    return task_path, spec


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="scan project and write .agent/ causal layer")
    p_scan.add_argument("project", type=Path, help="target project directory")
    p_scan.add_argument("--output-dir", type=Path, help="override .agent output directory")
    p_scan.add_argument("--no-write", action="store_true", help="analyze in memory only")
    p_scan.add_argument("--json", action="store_true")

    p_imp = sub.add_parser("impact", help="compute reverse blast radius for a module")
    p_imp.add_argument("project", type=Path)
    p_imp.add_argument("module", help="module path or stem")
    p_imp.add_argument("--json", action="store_true")

    p_hard = sub.add_parser("harden", help="turn a vague request into a concrete task spec")
    p_hard.add_argument("project", type=Path)
    p_hard.add_argument("requirement", help="natural-language request")
    p_hard.add_argument("--id", default="", help="explicit task slug")
    p_hard.add_argument("--output-dir", type=Path, help="override .agent output directory")
    p_hard.add_argument("--json", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    project = args.project.resolve()
    if not project.is_dir():
        print(f"error: project directory does not exist: {project}", file=sys.stderr)
        return 2

    model = scan_project(project)

    if args.command == "scan":
        written = None
        if not args.no_write:
            written = write_agent_layer(project, model, out_dir=args.output_dir)
        if args.json:
            payload = {**model, "agent_dir": str(written) if written else None}
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(
                f"Scanned {model['project_name']}: {model['code_modules']} code modules "
                f"across {model['total_files']} files."
            )
            if written:
                print(f"Wrote static causal layer to {written}")
        return 0

    if args.command == "impact":
        report = compute_impact(model, args.module)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(
                f"Impact for {args.module!r}: risk={report['risk_level']}, "
                f"direct={len(report['direct_dependents'])}, "
                f"transitive={len(report['transitive_dependents'])}, "
                f"tests={len(report['affected_tests'])}"
            )
            for dep in report["transitive_dependents"]:
                print(f"  <- {dep}")
        return 0

    task_path, spec = harden_requirement(
        project, model, args.requirement, task_id=args.id, out_dir=args.output_dir
    )
    if args.json:
        print(json.dumps({**spec, "task_spec_path": str(task_path)}, ensure_ascii=False, indent=2))
    else:
        print(f"Hardened task spec [{spec['risk_level']} risk] -> {task_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
