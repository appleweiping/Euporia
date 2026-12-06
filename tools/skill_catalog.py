#!/usr/bin/env python3
"""Compatibility facade delegating to the `euporia` capability governance engine.

Preserves CLI and Python import compatibility (`discover`, `validate`, `search`,
`_changed_skill_paths`, `main`) while routing all logic through `src/euporia/`.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Sequence

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from euporia.cli import _issue_limit, _positive_int, _print_issues, changed_skill_paths  # noqa: E402
from euporia.parser import (  # noqa: E402
    Issue,
    SkillIR as Skill,
    discover_skills as discover,
    read_skill,
    repo_root as _repo_root,
    validate_skills as validate,
)
from euporia.router import search_skills_compat as search  # noqa: E402

_changed_skill_paths = changed_skill_paths

__all__ = [
    "Issue",
    "Skill",
    "_changed_skill_paths",
    "discover",
    "main",
    "read_skill",
    "search",
    "validate",
]


def _print_search(results: Sequence[tuple[int, Skill]], as_json: bool) -> None:
    if as_json:
        print(
            json.dumps(
                [{"score": score, **skill.to_dict()} for score, skill in results],
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    for score, skill in results:
        summary = " ".join(skill.description.split())
        if len(summary) > 120:
            summary = summary[:117] + "..."
        print(f"{score:>3}  {skill.name:<36} {skill.path}")
        print(f"     {summary}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", help="repository root (defaults to the parent of tools/)"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    search_parser = subparsers.add_parser(
        "search", help="rank skills for a natural-language intent"
    )
    search_parser.add_argument("query", nargs="+", help="intent to search for")
    search_parser.add_argument("--limit", type=_positive_int, default=10)
    search_parser.add_argument("--collection", default="")
    search_parser.add_argument("--json", action="store_true")

    catalog_parser = subparsers.add_parser(
        "catalog", help="emit the discovered skill catalog"
    )
    catalog_parser.add_argument("--collection", default="")
    catalog_parser.add_argument("--json", action="store_true")

    validate_parser = subparsers.add_parser(
        "validate", help="validate Agent Skills metadata"
    )
    validate_parser.add_argument(
        "--strict", action="store_true", help="treat compatibility warnings as failures"
    )
    validate_parser.add_argument(
        "--changed-from",
        help="strictly validate only SKILL.md files changed from this Git ref",
    )
    validate_parser.add_argument(
        "--max-issues",
        type=_issue_limit,
        default=50,
        help="maximum text issues to print; -1 prints all",
    )
    validate_parser.add_argument("--json", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = _repo_root(args.root)
    try:
        skills = discover(root)
    except (FileNotFoundError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.command == "search":
        _print_search(
            search(skills, " ".join(args.query), args.limit, args.collection), args.json
        )
        return 0
    if args.command == "catalog":
        selected = [
            item
            for item in skills
            if not args.collection or item.collection == args.collection
        ]
        if args.json:
            print(
                json.dumps(
                    [item.to_dict() for item in selected], ensure_ascii=False, indent=2
                )
            )
        else:
            counts = Counter(item.collection for item in selected)
            print(f"Discovered {len(selected)} skill manifest(s).")
            for collection, count in sorted(
                counts.items(), key=lambda item: (-item[1], item[0])
            ):
                print(f"{count:>5}  {collection or '(root)'}")
        return 0

    issues = validate(skills, root=root)
    if args.changed_from:
        try:
            changed = _changed_skill_paths(root, args.changed_from)
        except RuntimeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        issues = [item for item in issues if item.path in changed]
        args.strict = True
    _print_issues(issues, args.json, args.max_issues)
    errors = sum(item.severity == "error" for item in issues)
    warnings = sum(item.severity == "warning" for item in issues)
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
