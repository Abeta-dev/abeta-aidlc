#!/usr/bin/env python3
"""Unit and integration tests for Abeta-dev/abeta-aidlc MCP server, graph, and harness."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mcp"))
from server import AbetaAidlcMCP  # noqa: E402


class TestAbetaAidlcMCP(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mcp = AbetaAidlcMCP(ROOT)

    def test_initialize_and_tools_list(self) -> None:
        init_resp = self.mcp.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertIsNotNone(init_resp)
        assert init_resp is not None
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "abeta-aidlc-mcp")

        list_resp = self.mcp.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert list_resp is not None
        names = [t["name"] for t in list_resp["result"]["tools"]]
        self.assertEqual(
            names,
            [
                "abeta_route_task",
                "abeta_lookup_symbol",
                "abeta_check_wire_contract",
                "abeta_search_rag",
                "abeta_ecosystem_status",
            ],
        )

    def test_route_task_push_notifications(self) -> None:
        res = self.mcp.call_tool(
            "abeta_route_task",
            {"task": "Send W3C Web Push VAPID and direct APNs .p8 push notifications from Go to React and KMP", "limit": 4},
        )
        matched_ids = [m["id"] for m in res["matches"]]
        self.assertIn("go-app-kit", matched_ids)
        self.assertEqual(len(res["grounding_order"]), 6)

    def test_lookup_symbol_cross_repo(self) -> None:
        for sym, repo in [
            ("NewAPNSSender", "go-app-kit"),
            ("PGStore", "sdui-bff"),
            ("PushClient", "react-libs"),
            ("PushCoordinator", "kmp"),
            ("ValidateGSTIN", "go-fintech-india"),
        ]:
            res = self.mcp.call_tool("abeta_lookup_symbol", {"query": sym, "repo": repo})
            self.assertGreaterEqual(res["count"], 1, f"Expected symbol {sym} in {repo}")
            self.assertEqual(res["symbols"][0]["repo"], repo)

    def test_wire_contracts_and_rag_search(self) -> None:
        push_c = self.mcp.call_tool("abeta_check_wire_contract", {"contract_id": "push-wire-v1"})
        self.assertEqual(push_c["max_payload_bytes"], 4096)
        self.assertIn("apns_ios", push_c["transports"])

        india_c = self.mcp.call_tool("abeta_check_wire_contract", {"contract_id": "india-tax-kyc-v1"})
        self.assertEqual(len(india_c["tds_sections"]), 10)
        self.assertIn("194R", india_c["tds_sections"])
        self.assertEqual(india_c["tds_payment_code_routes"]["194A(BANK_SENIOR)"], "393(1)-1020")
        self.assertEqual(india_c["tds_payment_code_routes"]["194R(INKIND)"], "393(1)-1034")
        self.assertEqual(len(india_c["golden_vector_fixtures"]), 3)
        self.assertEqual(india_c["validators"]["gstin"]["position_13_charset"], "[1-9A-Z]")
        self.assertEqual(india_c["validators"]["pan"]["position_4_entity_charset"], "[ABCFGHLJPT]")

        imp_c = self.mcp.call_tool("abeta_check_wire_contract", {"contract_id": "impersonation-wire-v1"})
        self.assertEqual(imp_c["headers"]["active"], "X-Impersonation-Active")
        self.assertEqual(imp_c["headers"]["mode"], "X-Impersonation-Mode")
        self.assertIn("IMPERSONATION_EXPIRED", imp_c["error_codes"])
        self.assertIn("IMPERSONATION_BLOCKED", imp_c["error_codes"])

        env_c = self.mcp.call_tool("abeta_check_wire_contract", {"contract_id": "http-envelope-v1"})
        self.assertEqual(env_c["headers"]["request_id"], "X-Request-ID")
        self.assertTrue(env_c["error_envelope"]["opaque_500_policy"]["forbid_raw_error_leak"])

        rag_res = self.mcp.call_tool("abeta_search_rag", {"query": "NewAPNSSender", "limit": 3})
        self.assertGreaterEqual(len(rag_res["results"]), 1)
        self.assertEqual(rag_res["results"][0]["repo"], "go-app-kit")

    def test_stdio_jsonrpc_roundtrip(self) -> None:
        reqs = "\n".join(
            [
                json.dumps({"jsonrpc": "2.0", "id": 10, "method": "initialize"}),
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 11,
                        "method": "tools/call",
                        "params": {"name": "abeta_ecosystem_status", "arguments": {}},
                    }
                ),
            ]
        ) + "\n"
        proc = subprocess.run(
            [sys.executable, str(ROOT / "mcp" / "server.py")],
            input=reqs,
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )
        lines = [json.loads(l) for l in proc.stdout.strip().splitlines() if l.strip()]
        self.assertEqual(len(lines), 2)
        status = json.loads(lines[1]["result"]["content"][0]["text"])
        self.assertEqual(status["stats"]["repositories"], 8)
        self.assertEqual(status["stats"]["hub_skills"], 11)
        self.assertEqual(status["stats"]["supported_ides"], 8)
        self.assertEqual(len(status["hub_skills"]), 11)
        self.assertEqual(len(status["supported_ides"]), 8)
        self.assertGreater(status["stats"]["total_symbols"], 2500)

    def test_wire_parity_override_repo_pass_and_detect_drift(self) -> None:
        script = str(ROOT / "harness" / "wire_parity_check.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            push_file = tmp_path / "internal" / "domain" / "push.go"
            push_file.parent.mkdir(parents=True, exist_ok=True)
            push_file.write_text(
                'package domain\n'
                'const (\n'
                '  T1 = "web_vapid"; T2 = "fcm_web"; T3 = "fcm_android"; T4 = "fcm_ios"; T5 = "apns_ios"\n'
                '  P1 = "web_desktop"; P2 = "web_android"; P3 = "web_ios_pwa"; P4 = "android"; P5 = "ios"; P6 = "desktop"\n'
                ')\n',
                encoding="utf-8",
            )
            (tmp_path / "AGENTS.md").write_text("23 snippet types, 18 action types\n", encoding="utf-8")
            router_file = tmp_path / "internal" / "handler" / "router.go"
            router_file.parent.mkdir(parents=True, exist_ok=True)
            router_file.write_text('package handler\nconst TenantHeader = "X-Tenant-ID"\n', encoding="utf-8")

            ok = subprocess.run(
                [sys.executable, script, "--mode", "remote", "--override-repo", f"sdui-bff={tmp}"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("overrides: sdui-bff", ok.stdout)

            # Corrupt push.go by removing apns_ios and confirm harness blocks PR pre-merge
            push_file.write_text(
                push_file.read_text(encoding="utf-8").replace("apns_ios", "removed_transport"),
                encoding="utf-8",
            )
            bad = subprocess.run(
                [sys.executable, script, "--mode", "remote", "--override-repo", f"sdui-bff={tmp}"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(bad.returncode, 1)
            self.assertIn("missing transport 'apns_ios'", bad.stderr)

    def test_wire_parity_detects_tds_and_impersonation_drift(self) -> None:
        script = str(ROOT / "harness" / "wire_parity_check.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # Corrupt go-fintech-india override missing TDS 194R
            (tmp_path / "tds.go").write_text('package fintechin\nconst A = "194C_IND"\n', encoding="utf-8")
            (tmp_path / "upi.go").write_text("package fintechin\n// [a-zA-Z0-9]\n", encoding="utf-8")
            (tmp_path / "gst_tax.go").write_text("package fintechin\n", encoding="utf-8")

            bad = subprocess.run(
                [sys.executable, script, "--mode", "remote", "--override-repo", f"go-fintech-india={tmp}"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(bad.returncode, 1)
            self.assertIn("missing TDS section '194R'", bad.stderr)

    def test_wire_parity_detects_golden_vector_sha256_drift(self) -> None:
        script = str(ROOT / "harness" / "wire_parity_check.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "tds.go").write_text('package fintechin\nconst A = "194C_IND"\n', encoding="utf-8")
            (tmp_path / "upi.go").write_text("package fintechin\n// [a-zA-Z0-9]\n", encoding="utf-8")
            (tmp_path / "gst_tax.go").write_text("package fintechin\n// CalculateTaxableFromInclusive\n", encoding="utf-8")
            td = tmp_path / "testdata"
            td.mkdir(parents=True, exist_ok=True)
            for fname in (
                "golden_gst_fy2025-26.json",
                "golden_tds_fy2025-26.json",
                "golden_tds_fy2026-27.json",
            ):
                (td / fname).write_text('{"schema_version": 1, "vectors": []}\n', encoding="utf-8")

            bad = subprocess.run(
                [sys.executable, script, "--mode", "remote", "--override-repo", f"go-fintech-india={tmp}"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(bad.returncode, 1)
            self.assertIn("Golden vector SHA-256 drift in golden_tds_fy2026-27.json", bad.stderr)

    def test_wire_parity_strict_parity_and_legacy_alias_flags(self) -> None:
        script = str(ROOT / "harness" / "wire_parity_check.py")
        for flag in ("--strict-parity", "--strict-wave2"):
            res = subprocess.run(
                [sys.executable, script, "--help"],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn(flag, res.stdout)


if __name__ == "__main__":
    unittest.main()
