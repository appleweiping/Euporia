#!/usr/bin/env python3
"""Fail if a relative Markdown link or `#anchor` in a tracked `.md` file does not resolve.

Usage: python3 tools/check_links.py [--root PATH]

Checks both:
  1. Relative file/directory paths (`foo/bar.md`, `../skills/x`)
  2. Heading `#anchor` fragments inside local `.md` targets (`#section`, `other.md#section`)
Code blocks and inline code spans are ignored.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
HTML_ID_RE = re.compile(r"""\b(?:id|name)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
INLINE_MARKUP_RE = re.compile(r"[`*_~]|\[([^\]]+)\]\([^)]+\)")
SKIP_PREFIXES = ("http://", "https://", "mailto:", "data:", "tel:")


def _github_slug(heading: str) -> str:
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    cleaned = cleaned.replace("`", "")
    chars: list[str] = []
    for ch in cleaned.strip().lower():
        if ch in {" ", "\t"}:
            chars.append("-")
            continue
        cat = unicodedata.category(ch)
        if ch == "-" or ch == "_" or cat.startswith(("L", "N")):
            chars.append(ch)
    return "".join(chars).strip()


def extract_anchors(md_path: Path, cache: dict[Path, set[str]]) -> set[str]:
    resolved = md_path.resolve()
    if resolved in cache:
        return cache[resolved]
    anchors: set[str] = set()
    seen: Counter[str] = Counter()
    in_fence = False
    for line in resolved.read_text(encoding="utf-8", errors="replace").splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for html_id in HTML_ID_RE.findall(line):
            anchors.add(html_id.strip().lower())
        m = HEADING_RE.match(line)
        if m:
            base = _github_slug(m.group(1))
            if base:
                idx = seen[base]
                seen[base] += 1
                anchors.add(base if idx == 0 else f"{base}-{idx}")
    cache[resolved] = anchors
    return anchors


def tracked_markdown(root: Path) -> list[Path]:
    out = subprocess.run(
        ["git", "-C", str(root), "-c", "core.quotePath=false", "ls-files", "-z", "*.md"],
        check=True,
        capture_output=True,
    ).stdout.decode("utf-8")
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
            "*.md",
        ],
        check=True,
        capture_output=True,
    ).stdout.decode("utf-8")
    rels = sorted({p for p in (*out.split("\0"), *others.split("\0")) if p})
    return [root / p for p in rels if (root / p).is_file()]


def broken_links(path: Path, root: Path, anchor_cache: dict[Path, set[str]]) -> list[str]:
    problems: list[str] = []
    in_fence = False
    for number, line in enumerate(
        path.read_text(encoding="utf-8", errors="replace").splitlines(), 1
    ):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        line_no_code = re.sub(r"`[^`]*`", "", line)
        for target in LINK_RE.findall(line_no_code):
            if target.startswith(SKIP_PREFIXES):
                continue
            raw_rel, has_hash, raw_frag = target.partition("#")
            relative = unquote(raw_rel)
            frag = unquote(raw_frag).strip().lower()

            if not relative:
                resolved = path.resolve()
            else:
                resolved = (path.parent / relative).resolve()
                if not resolved.exists():
                    problems.append(f"{path.relative_to(root)}:{number}: missing path '{target}'")
                    continue

            if has_hash and frag:
                md_target = (
                    resolved / "README.md"
                    if resolved.is_dir() and (resolved / "README.md").is_file()
                    else resolved
                )
                if md_target.is_file() and md_target.suffix.casefold() == ".md":
                    valid_anchors = extract_anchors(md_target, anchor_cache)
                    if frag not in valid_anchors:
                        problems.append(
                            f"{path.relative_to(root)}:{number}: missing #anchor '{target}'"
                        )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=Path(__file__).resolve().parents[1], type=Path)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    files = tracked_markdown(root)
    anchor_cache: dict[Path, set[str]] = {}
    problems = [p for f in files for p in broken_links(f, root, anchor_cache)]
    for problem in problems:
        print(problem)
    print(f"Checked {len(files)} Markdown files: {len(problems)} broken relative link(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
