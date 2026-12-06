"""Unified Command-Line Interface for Euporia (`Εὐπορία`)."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

from . import __version__
from .collision import analyze_collisions
from .evals import run_benchmark
from .linker import AGENT_GLOBAL_DIRS, link_skills, unlink_skills
from .lockfile import build_lockfile_payload, verify_lockfile, write_lockfile
from .mcp_server import serve_stdio
from .parser import Issue, discover_skills, repo_root, validate_skills
from .receipts import ReceiptStore
from .router import BILINGUAL_SYNONYMS, route_query
from .security import audit_repository, audit_skill_directory


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be at least 1")
    return parsed


def _issue_limit(value: str) -> int:
    parsed = int(value)
    if parsed < -1:
        raise argparse.ArgumentTypeError("value must be -1 or greater")
    return parsed


def changed_skill_paths(root: Path, ref: str) -> set[str]:
    commands = [
        ["diff", "--name-only", "-z", "--diff-filter=ACMR", f"{ref}...HEAD"],
        ["diff", "--name-only", "-z", "--diff-filter=ACMR", "HEAD"],
        ["diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR"],
        ["ls-files", "--others", "--exclude-standard", "-z"],
    ]
    paths: set[str] = set()
    for arguments in commands:
        command = ["git", "-C", str(root), "-c", "core.quotePath=false", *arguments]
        result = subprocess.run(command, check=False, capture_output=True)
        if result.returncode:
            stderr = result.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(stderr or f"failed: {' '.join(command)}")
        paths.update(
            path
            for path in result.stdout.decode("utf-8", errors="surrogateescape").split("\0")
            if path
        )
    return {path for path in paths if path.endswith("/SKILL.md") or path == "SKILL.md"}


def _print_issues(issues: Sequence[Issue], as_json: bool, max_issues: int) -> None:
    if as_json:
        counts = Counter(item.severity for item in issues)
        print(
            json.dumps(
                {"summary": dict(counts), "issues": [item.__dict__ for item in issues]},
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    visible = issues if max_issues < 0 else issues[:max_issues]
    for item in visible:
        print(f"{item.severity.upper():7} {item.code:<24} {item.path}: {item.message}")
    if len(visible) < len(issues):
        print(
            f"... {len(issues) - len(visible)} additional issue(s) omitted; use --max-issues -1 or --json for all details."
        )
    counts = Counter(item.severity for item in issues)
    print(f"Validated with {counts['error']} error(s) and {counts['warning']} warning(s).")


def _export_site_bundle(root: Path) -> dict[str, Any]:
    skills = discover_skills(root)
    lock_payload = build_lockfile_payload(root, skills=skills)
    collisions = analyze_collisions(skills)
    benchmark = run_benchmark(root)
    return {
        "version": __version__,
        "skills": [s.to_dict() for s in skills if not s.parse_error and s.name],
        "lock_summary": lock_payload["summary"],
        "lockfile_sha256": lock_payload["lockfile_sha256"],
        "upstream_packs": lock_payload["upstream_packs"],
        "collisions": collisions,
        "benchmark": benchmark,
        "synonyms": {k: sorted(v) for k, v in BILINGUAL_SYNONYMS.items()},
    }


def _run_guided_demo(root: Path) -> int:
    skills = discover_skills(root)
    lock_problems = verify_lockfile(root)
    collisions = analyze_collisions(skills)
    profile = collisions["progressive_context_profile"]

    print("Euporia Guided Walkthrough (Capability Governance & Curated Skill Suite)")
    print("=" * 72)
    print(
        f"1. Supply-Chain Inventory : {len(skills)} local curated skills across "
        f"{len({s.collection for s in skills})} domains"
    )
    lock_state = "VERIFIED" if not lock_problems else f"DRIFT ({len(lock_problems)} issue(s))"
    print(f"   Lockfile Status        : {lock_state}")
    print(
        f"   Progressive Disclosure : L0 index = {profile['total_l0_index_tokens']} tok | "
        f"typical turn = {profile['typical_routed_turn_tokens']} tok vs "
        f"{profile['eager_unmanaged_tokens']} tok eager ({profile['tokens_saved_pct']}% saved)"
    )
    print()

    sample_queries = [
        "帮我看下微信和飞书未读消息，先拟好回复存草稿箱别发出去",
        "check the reverse blast radius before refactoring router.py",
        "tidy my cluttered Downloads folder behind junctions and keep a rollback manifest",
        "solve the 3D Navier-Stokes equations on a spectral mesh",
    ]
    print("2. Contrastive Intent Routing & Negative-Boundary Calibration")
    print("-" * 72)
    for q in sample_queries:
        decision = route_query(skills, q, limit=2)
        picked = ", ".join(decision.selected) if decision.selected else "(none - abstained)"
        print(f"   Request  : {q}")
        print(
            f"   Decision : {decision.action.upper():<8} -> {picked} "
            f"(margin {decision.margin:.2f}, saved {decision.context_budget['tokens_saved_pct']}% context)"
        )
        print(f"   Reason   : {decision.rationale}")
        print()

    print("3. Transactional Approval-Receipt Lifecycle (Temporary Sandbox)")
    print("-" * 72)
    with tempfile.TemporaryDirectory() as tmp:
        store = ReceiptStore(Path(tmp))
        staged = store.stage(
            skill="communication-assistant",
            action="prefill-wechat-reply",
            target="Alice (Project Sync)",
            summary="Prefill Chinese reply into WeChat input box without sending",
            parameters={"platform": "wechat", "draft": "我下午看完架构图给你答复。"},
            rollback_hint="Clear input buffer or cancel outbox draft",
        )
        print(f"   [STAGED]   {staged.receipt_id} | seal={staged.plan_sha256[:16]}... | status={staged.status}")
        approved = store.approve(staged.receipt_id, note="Reviewed recipient and wording")
        print(f"   [APPROVED] {approved.receipt_id} | status={approved.status} ({approved.approval_note})")
        applied = store.apply(staged.receipt_id, note="Text placed into input box; send withheld")
        print(f"   [APPLIED]  {applied.receipt_id} | status={applied.status}")

    print()
    print("Tip: Run 'python3 -m euporia studio' or open 'site/index.html' for the interactive web workbench.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="euporia",
        description="Euporia (Εὐπορία): Supply-Chain Verified, Collision-Aware, Receipt-Gated Capability Runtime",
    )
    parser.add_argument("--version", action="version", version=f"euporia {__version__}")
    parser.add_argument("--root", help="repository root (defaults to repository parent of src/)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="validate SKILL.md manifests and openai.yaml contracts")
    p_val.add_argument("--strict", action="store_true", help="treat warnings as failures")
    p_val.add_argument("--changed-from", help="strictly validate only SKILL.md files changed from Git ref")
    p_val.add_argument("--max-issues", type=_issue_limit, default=50)
    p_val.add_argument("--json", action="store_true")

    p_cat = sub.add_parser("catalog", help="list discovered skills and progressive token tiers")
    p_cat.add_argument("--collection", default="")
    p_cat.add_argument("--json", action="store_true")

    p_route = sub.add_parser("route", aliases=["search"], help="route a natural-language task")
    p_route.add_argument("query", nargs="+", help="natural-language request")
    p_route.add_argument("--limit", type=_positive_int, default=5)
    p_route.add_argument("--collection", default="")
    p_route.add_argument("--json", action="store_true")

    p_col = sub.add_parser("collisions", help="compute pairwise trigger collision matrix")
    p_col.add_argument("--json", action="store_true")

    p_aud = sub.add_parser("audit", help="run static supply-chain, secret, and path boundary audit")
    p_aud.add_argument("--skill-dir", type=Path, help="audit a single external or local skill directory")
    p_aud.add_argument("--strict", action="store_true")
    p_aud.add_argument("--json", action="store_true")

    p_lock = sub.add_parser("lock", help="write or verify skills.lock.json")
    p_lock.add_argument("--verify", action="store_true", help="verify on-disk lockfile without writing")
    p_lock.add_argument("--json", action="store_true")

    p_link = sub.add_parser("link", help="link verified skills into agent skill directories")
    p_link.add_argument(
        "--agent",
        action="append",
        dest="agents",
        choices=sorted(AGENT_GLOBAL_DIRS),
        required=True,
        help="target agent(s): claude, codex, cursor, opencode, gemini",
    )
    p_link.add_argument("--skill", action="append", dest="skills", default=[])
    p_link.add_argument("--project", type=Path, help="link into <project>/.<agent>/skills instead of $HOME")
    p_link.add_argument("--unlink", action="store_true", help="remove links pointing to this repo")
    p_link.add_argument("--dry-run", action="store_true")
    p_link.add_argument("--json", action="store_true")

    p_rcpt = sub.add_parser("receipt", help="manage tamper-sealed execution receipts")
    rcpt_sub = p_rcpt.add_subparsers(dest="receipt_cmd", required=True)
    r_stage = rcpt_sub.add_parser("stage", help="stage a dry-run receipt")
    r_stage.add_argument("--skill", required=True)
    r_stage.add_argument("--action", required=True)
    r_stage.add_argument("--target", required=True)
    r_stage.add_argument("--summary", required=True)
    r_stage.add_argument("--rollback-hint", default="")
    r_app = rcpt_sub.add_parser("approve", help="approve a staged receipt")
    r_app.add_argument("receipt_id")
    r_app.add_argument("--note", default="Approved by user")
    r_exec = rcpt_sub.add_parser("apply", help="mark an approved receipt as applied")
    r_exec.add_argument("receipt_id")
    r_exec.add_argument("--note", default="Execution completed")
    r_rb = rcpt_sub.add_parser("rollback", help="mark an applied receipt as rolled back")
    r_rb.add_argument("receipt_id")
    r_rb.add_argument("--note", default="Rolled back")
    r_ls = rcpt_sub.add_parser("list", help="list receipts")
    r_ls.add_argument("--status", default="")
    r_ls.add_argument("--json", action="store_true")

    p_eval = sub.add_parser("eval", help="run deterministic routing, abstention, and security benchmarks")
    p_eval.add_argument("--json", action="store_true")

    sub.add_parser("demo", help="run a human-readable interactive walkthrough in the terminal")

    p_studio = sub.add_parser("studio", help="serve the local interactive Euporia web workbench")
    p_studio.add_argument("--port", type=int, default=8765)
    p_studio.add_argument("--host", default="127.0.0.1")

    sub.add_parser("mcp", help="run the zero-dependency JSON-RPC 2.0 Stdio MCP server")

    p_exp = sub.add_parser("export-site-data", help="write site/data.js bundle for the static web workbench")
    p_exp.add_argument("--output", type=Path, help="default: <root>/site/data.js")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = repo_root(args.root)

    if args.command == "mcp":
        return serve_stdio(root)

    if args.command == "audit":
        findings = (
            audit_skill_directory(args.skill_dir, root=root)
            if args.skill_dir
            else audit_repository(root)
        )
        if args.json:
            print(json.dumps([f.to_dict() for f in findings], ensure_ascii=False, indent=2))
        else:
            for item in findings:
                print(
                    f"{item.severity.upper():8} {item.code:<28} {item.path}:{item.line} — {item.message}"
                )
            print(f"Trust audit completed: {len(findings)} finding(s).")
        critical_or_high = any(f.severity in {"critical", "high"} for f in findings)
        return 1 if critical_or_high or (args.strict and findings) else 0

    try:
        skills = discover_skills(root)
    except (FileNotFoundError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.command == "validate":
        issues = validate_skills(skills, root=root)
        if args.changed_from:
            try:
                changed = changed_skill_paths(root, args.changed_from)
            except RuntimeError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 2
            issues = [item for item in issues if item.path in changed]
            args.strict = True
        _print_issues(issues, args.json, args.max_issues)
        errors = sum(item.severity == "error" for item in issues)
        warnings = sum(item.severity == "warning" for item in issues)
        return 1 if errors or (args.strict and warnings) else 0

    if args.command == "catalog":
        selected = [
            s for s in skills if not args.collection or s.collection == args.collection
        ]
        if args.json:
            print(json.dumps([s.to_dict() for s in selected], ensure_ascii=False, indent=2))
        else:
            print(f"Discovered {len(selected)} skill manifest(s) in {root.name}:")
            for s in selected:
                print(
                    f"  {s.name:<30} [{s.collection:<10}] "
                    f"L0={s.l0_tokens:>3}t  L1={s.l1_tokens:>4}t ({s.line_count:>3}L)  "
                    f"L2={s.l2_tokens:>5}t  mode={s.execution_mode}"
                )
        return 0

    if args.command in {"route", "search"}:
        decision = route_query(
            skills, " ".join(args.query), limit=args.limit, collection=args.collection
        )
        if args.json:
            print(json.dumps(decision.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(
                f"Decision: {decision.action.upper()} | Margin: {decision.margin:.2f} | "
                f"Context saved: {decision.context_budget['tokens_saved_pct']}%"
            )
            print(f"Rationale: {decision.rationale}")
            for cand in decision.candidates:
                summary = " ".join(cand.skill.description.split())
                if len(summary) > 110:
                    summary = summary[:107] + "..."
                print(
                    f"  {cand.score:>6.2f} ({cand.probability * 100:>4.1f}%)  "
                    f"{cand.skill.name:<30} {cand.skill.path}"
                )
                print(f"                 {summary}")
        return 0

    if args.command == "collisions":
        report = analyze_collisions(skills)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            prof = report["progressive_context_profile"]
            print(
                f"Pairwise Collision Check across {report['skill_count']} skills: "
                f"{report['collision_count']} collision(s), {report['watch_count']} watch pair(s), "
                f"max IDF-Jaccard={report['max_idf_jaccard']:.3f}"
            )
            print(
                f"Progressive Context: L0={prof['total_l0_index_tokens']} tok | "
                f"typical turn={prof['typical_routed_turn_tokens']} tok | "
                f"eager={prof['eager_unmanaged_tokens']} tok ({prof['compression_ratio']}x compression)"
            )
            for pair in report["pairs"][:8]:
                print(
                    f"  {pair['status'].upper():<9} {pair['skill_a']} <-> {pair['skill_b']}: "
                    f"J_idf={pair['idf_jaccard']:.3f}, cos={pair['cosine']:.3f} "
                    f"({', '.join(pair['shared_terms'][:4])})"
                )
        return 1 if report["collision_count"] > 0 else 0

    if args.command == "lock":
        if args.verify:
            problems = verify_lockfile(root)
            if args.json:
                print(json.dumps({"verified": not problems, "problems": problems}, indent=2))
            elif problems:
                for p in problems:
                    print(f"DRIFT: {p}")
            else:
                print("Lockfile verified: 0 Merkle or upstream commit drift issue(s).")
            return 1 if problems else 0
        target, payload = write_lockfile(root)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(
                f"Wrote {target.name} (seal {payload['lockfile_sha256'][:16]}...): "
                f"{payload['summary']['local_skill_count']} local skills, "
                f"{payload['summary']['upstream_pack_count']} pinned upstream packs."
            )
        return 0

    if args.command == "link":
        ops = (
            unlink_skills(
                root,
                agents=args.agents,
                skill_names=args.skills,
                project_root=args.project,
            )
            if args.unlink
            else link_skills(
                root,
                agents=args.agents,
                skill_names=args.skills,
                project_root=args.project,
                dry_run=args.dry_run,
            )
        )
        if args.json:
            print(json.dumps([o.to_dict() for o in ops], ensure_ascii=False, indent=2))
        else:
            for op in ops:
                print(f"{op.status.upper():<15} [{op.agent}] {op.skill} -> {op.destination}")
        return 1 if any(o.status == "conflict" for o in ops) else 0

    if args.command == "receipt":
        store = ReceiptStore(root / ".euporia" / "receipts")
        if args.receipt_cmd == "stage":
            rcpt = store.stage(
                skill=args.skill,
                action=args.action,
                target=args.target,
                summary=args.summary,
                rollback_hint=args.rollback_hint,
            )
            print(json.dumps(rcpt.to_dict(), ensure_ascii=False, indent=2))
            return 0
        if args.receipt_cmd == "approve":
            rcpt = store.approve(args.receipt_id, note=args.note)
            print(json.dumps(rcpt.to_dict(), ensure_ascii=False, indent=2))
            return 0
        if args.receipt_cmd == "apply":
            rcpt = store.apply(args.receipt_id, note=args.note)
            print(json.dumps(rcpt.to_dict(), ensure_ascii=False, indent=2))
            return 0
        if args.receipt_cmd == "rollback":
            rcpt = store.rollback(args.receipt_id, note=args.note)
            print(json.dumps(rcpt.to_dict(), ensure_ascii=False, indent=2))
            return 0
        items = store.list_receipts(status=args.status)
        if args.json:
            print(json.dumps([i.to_dict() for i in items], ensure_ascii=False, indent=2))
        else:
            for i in items:
                print(f"{i.receipt_id} [{i.status}] {i.skill}:{i.action} -> {i.target}")
        return 0

    if args.command == "eval":
        report = run_benchmark(root)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            er = report["euporia_router"]
            fb = report["flat_bow_baseline"]
            sec = report["adversarial_trust_gate"]
            ctx = report["progressive_context"]
            print("Euporia Empirical Evaluation Suite")
            print("=" * 68)
            print(
                f"Positive Routing Recall@1   : Euporia {er['recall_at_1']*100:5.1f}% "
                f"({er['hits']}/{report['positive_queries']}) vs Flat BoW {fb['recall_at_1']*100:5.1f}% "
                f"({fb['hits']}/{report['positive_queries']})"
            )
            print(
                f"Mean Top-1 Margin           : Euporia {er['mean_margin']:.3f} "
                f"vs Flat BoW {fb['mean_margin']:.3f}"
            )
            print(
                f"Out-of-Scope Abstention     : Euporia {er['abstention_accuracy']*100:5.1f}% "
                f"vs Flat BoW {fb['abstention_accuracy']*100:5.1f}%"
            )
            print(
                f"Adversarial Hazard Recall   : {sec['detection_recall']*100:5.1f}% "
                f"({sec['detected_probes']}/{sec['total_probes']} synthetic attacks blocked)"
            )
            print(
                f"Progressive Token Savings   : {ctx['tokens_saved_pct']}% "
                f"({ctx['compression_ratio']}x compression vs eager full-pack load)"
            )
        failed = report["euporia_router"]["recall_at_1"] < 1.0 or (
            report["adversarial_trust_gate"]["detection_recall"] < 1.0
        )
        return 1 if failed else 0

    if args.command == "demo":
        return _run_guided_demo(root)

    if args.command == "export-site-data":
        bundle = _export_site_bundle(root)
        out_path = (args.output or (root / "site" / "data.js")).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        js = (
            "// Auto-generated by `python3 -m euporia export-site-data` — do not edit by hand.\n"
            f"window.EUPORIA_DATA = {json.dumps(bundle, ensure_ascii=False, indent=2)};\n"
        )
        out_path.write_text(js, encoding="utf-8")
        print(f"Exported workbench data bundle -> {out_path}")
        return 0

    if args.command == "studio":
        site_dir = root / "site"
        if not (site_dir / "index.html").is_file():
            print(f"error: missing workbench page at {site_dir / 'index.html'}", file=sys.stderr)
            return 2
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site_dir))
        with http.server.ThreadingHTTPServer((args.host, args.port), handler) as httpd:
            print(f"Euporia Workbench serving at http://{args.host}:{args.port}/")
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
