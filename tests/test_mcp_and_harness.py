#!/usr/bin/env python3
"""Unit and integration tests for Abeta-dev/abeta-aidlc MCP server, graph, and harness."""

from __future__ import annotations

import json
import subprocess
import sys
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
        self.assertEqual(status["stats"]["hub_skills"], 6)
        self.assertEqual(status["stats"]["supported_ides"], 8)
        self.assertEqual(len(status["hub_skills"]), 6)
        self.assertEqual(len(status["supported_ides"]), 8)
        self.assertGreater(status["stats"]["total_symbols"], 2500)


if __name__ == "__main__":
    unittest.main()
