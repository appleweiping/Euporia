from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from euporia.collision import analyze_collisions  # noqa: E402
from euporia.evals import run_benchmark  # noqa: E402
from euporia.linker import link_skills, unlink_skills  # noqa: E402
from euporia.lockfile import verify_lockfile, write_lockfile  # noqa: E402
from euporia.mcp_server import handle_mcp_request  # noqa: E402
from euporia.parser import discover_skills, validate_skills  # noqa: E402
from euporia.receipts import ReceiptStore  # noqa: E402
from euporia.router import route_query  # noqa: E402
from euporia.security import audit_repository, audit_skill_directory  # noqa: E402
from tools.check_links import broken_links  # noqa: E402


class EuporiaRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skills = discover_skills(ROOT)

    def test_strict_validation_and_repository_trust_audit_are_clean(self) -> None:
        issues = validate_skills(self.skills, root=ROOT)
        self.assertEqual([], issues)
        findings = audit_repository(ROOT)
        self.assertEqual([], findings)

    def test_lockfile_matches_live_merkle_digests_and_detects_tampering(self) -> None:
        self.assertEqual([], verify_lockfile(ROOT))
        with tempfile.TemporaryDirectory() as tmp:
            tampered_path = Path(tmp) / "skills.lock.json"
            write_lockfile(ROOT, lock_path=tampered_path)
            payload = json.loads(tampered_path.read_text(encoding="utf-8"))
            payload["local_skills"][0]["tree_sha256"] = "0" * 64
            tampered_path.write_text(json.dumps(payload), encoding="utf-8")
            drift = verify_lockfile(ROOT, lock_path=tampered_path)
            self.assertTrue(any("tamper seal" in d for d in drift))
            self.assertTrue(any("tree_sha256 drift" in d for d in drift))

    def test_benchmark_suite_achieves_full_recall_abstention_and_probe_detection(self) -> None:
        report = run_benchmark(ROOT)
        self.assertEqual(1.0, report["euporia_router"]["recall_at_1"])
        self.assertEqual(1.0, report["euporia_router"]["abstention_accuracy"])
        self.assertTrue(report["euporia_router"]["opt_in_persona_isolated"])
        self.assertEqual(1.0, report["adversarial_trust_gate"]["detection_recall"])
        self.assertGreater(report["euporia_router"]["recall_at_1"], report["flat_bow_baseline"]["recall_at_1"])

    def test_collision_matrix_has_zero_collisions_and_tenfold_compression(self) -> None:
        report = analyze_collisions(self.skills)
        self.assertEqual(0, report["collision_count"])
        self.assertGreater(
            report["progressive_context_profile"]["compression_ratio"], 9.0
        )

    def test_contrastive_router_abstains_on_single_verb_polysemy_trap(self) -> None:
        d1 = route_query(
            self.skills,
            "book a round-trip economy flight from Amsterdam to Kyoto next Tuesday",
        )
        self.assertEqual("abstain", d1.action)
        d2 = route_query(
            self.skills,
            "帮我订下周二从阿姆斯特丹去京都的往返机票",
        )
        self.assertEqual("abstain", d2.action)

    def test_receipt_store_enforces_approval_and_detects_post_approval_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ReceiptStore(Path(tmp))
            staged = store.stage(
                skill="workstation-maintenance",
                action="move-batch-01",
                target="Downloads/*.zip",
                summary="Archive 12 zip files",
                parameters={"count": 12},
            )
            with self.assertRaises(RuntimeError):
                store.apply(staged.receipt_id)

            store.approve(staged.receipt_id, note="Checked paths")
            applied = store.apply(staged.receipt_id)
            self.assertEqual("applied", applied.status)
            rolled = store.rollback(staged.receipt_id)
            self.assertEqual("rolled_back", rolled.status)

            # Tamper test on disk
            staged2 = store.stage(
                skill="communication-assistant",
                action="send-wechat",
                target="Alice",
                summary="Send reply",
                parameters={"message": "Hello"},
            )
            store.approve(staged2.receipt_id)
            rcpt_file = Path(tmp) / f"{staged2.receipt_id}.json"
            mutated = json.loads(rcpt_file.read_text(encoding="utf-8"))
            mutated["target"] = "Mallory"
            rcpt_file.write_text(json.dumps(mutated), encoding="utf-8")
            with self.assertRaises(RuntimeError):
                store.apply(staged2.receipt_id)

    def test_cross_agent_linker_creates_and_removes_canonical_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            planned = link_skills(
                ROOT,
                agents=["claude", "codex"],
                skill_names=["project-hardness"],
                project_root=proj,
                dry_run=True,
            )
            self.assertTrue(all(op.status == "planned" for op in planned))
            self.assertFalse((proj / ".claude" / "skills" / "project-hardness").exists())

            linked = link_skills(
                ROOT,
                agents=["claude"],
                skill_names=["project-hardness"],
                project_root=proj,
                dry_run=False,
            )
            self.assertEqual("linked", linked[0].status)
            self.assertTrue((proj / ".claude" / "skills" / "project-hardness" / "SKILL.md").is_file())

            idempotent = link_skills(
                ROOT,
                agents=["claude"],
                skill_names=["project-hardness"],
                project_root=proj,
            )
            self.assertEqual("already_linked", idempotent[0].status)

            removed = unlink_skills(
                ROOT,
                agents=["claude"],
                skill_names=["project-hardness"],
                project_root=proj,
            )
            self.assertEqual("removed", removed[0].status)
            self.assertFalse((proj / ".claude" / "skills" / "project-hardness").exists())

    def test_mcp_server_handles_initialize_list_and_tool_calls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            init_resp = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                root=ROOT,
            )
            self.assertEqual("euporia", init_resp["result"]["serverInfo"]["name"])

            list_resp = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                root=ROOT,
            )
            tool_names = {t["name"] for t in list_resp["result"]["tools"]}
            self.assertIn("euporia_route", tool_names)
            self.assertIn("euporia_stage_receipt", tool_names)

            route_resp = handle_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "euporia_route",
                        "arguments": {"query": "check blast radius in router.py"},
                    },
                },
                root=ROOT,
            )
            parsed = json.loads(route_resp["result"]["content"][0]["text"])
            self.assertEqual(["project-hardness"], parsed["selected"])

            rcpt_resp = handle_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "euporia_stage_receipt",
                        "arguments": {
                            "skill": "euporia-steward",
                            "action": "test-stage",
                            "target": "sandbox",
                            "summary": "MCP stage test",
                        },
                    },
                },
                root=ROOT,
                receipts_dir=Path(tmp),
            )
            staged = json.loads(rcpt_resp["result"]["content"][0]["text"])
            self.assertEqual("planned", staged["status"])

    def test_project_hardness_script_scans_and_hardens_task_spec(self) -> None:
        script = ROOT / "skills" / "engineering" / "project-hardness" / "scripts" / "hardness.py"
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / ".agent"
            res = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "harden",
                    str(ROOT),
                    "add strict anchor validation to check_links.py",
                    "--output-dir",
                    str(out_dir),
                    "--json",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            spec = json.loads(res.stdout)
            self.assertTrue(Path(spec["task_spec_path"]).is_file())
            self.assertIn("tools/check_links.py", spec["candidate_edit_paths"])

    def test_communication_outbox_blocks_path_traversal_and_unapproved_send(self) -> None:
        outbox = ROOT / "skills" / "connectors" / "communication-assistant" / "scripts" / "outbox.js"
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "COMMUNICATION_ASSISTANT_HOME": tmp}
            created = subprocess.run(
                [
                    "node",
                    str(outbox),
                    "create",
                    "--platform",
                    "wechat",
                    "--target",
                    "Alice",
                    "--message",
                    "测试草稿",
                ],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            item = json.loads(created.stdout)

            # Path traversal ID must fail
            traversal = subprocess.run(
                ["node", str(outbox), "show", "--id", "../../etc/passwd"],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertNotEqual(0, traversal.returncode)

            # Marking as sent before approve must fail
            premature_send = subprocess.run(
                ["node", str(outbox), "mark", "--id", item["id"], "--status", "sent"],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertNotEqual(0, premature_send.returncode)

            # Approve then send succeeds
            subprocess.run(
                ["node", str(outbox), "approve", "--id", item["id"]],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            approved_send = subprocess.run(
                ["node", str(outbox), "mark", "--id", item["id"], "--status", "sent"],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual("sent", json.loads(approved_send.stdout)["status"])

    def test_markdown_link_checker_catches_missing_heading_anchors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            doc = base / "doc.md"
            doc.write_text("# Real Section\n\nSee [bad](#nonexistent-anchor).\n", encoding="utf-8")
            errs = broken_links(doc, base, {})
            self.assertEqual(1, len(errs))
            self.assertIn("missing #anchor", errs[0])

    def test_no_badges_or_checkmark_cross_symbols_in_docs_or_site(self) -> None:
        forbidden_chars = {"✓", "✗", "✔", "✘", "√", "×"}
        targets = [
            ROOT / "README.md",
            ROOT / "README.zh-CN.md",
            ROOT / "SKILL-INDEX.md",
            ROOT / "site" / "index.html",
            ROOT / "site" / "styles.css",
            ROOT / "site" / "app.js",
        ]
        for path in targets:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("img.shields.io", text, f"shields.io badge found in {path.name}")
            found = forbidden_chars & set(text)
            self.assertEqual(set(), found, f"forbidden symbols {found} found in {path.name}")


if __name__ == "__main__":
    unittest.main()
