#!/usr/bin/env python3
"""
Abeta-dev Federated Ecosystem MCP Server (JSON-RPC 2.0 over stdio, zero external dependencies).

Exposes 5 deterministic grounding tools across all 8 active Abeta-dev repositories:
  1. abeta_route_task           - Matches a task to target repos, packages, skills & 6-step grounding order
  2. abeta_lookup_symbol        - Resolves exact repo, package, file:line & GitHub URL across all 8 repos
  3. abeta_check_wire_contract  - Returns frozen canonical cross-repo wire contracts (push-wire-v1, sdui-wire-v1, india-tax-kyc-v1, impersonation-wire-v1, http-envelope-v1)
  4. abeta_search_rag           - Searches federated graph/rag-chunks.jsonl with BM25 lexical+symbol scoring
  5. abeta_ecosystem_status     - Returns canonical versions, graph stats & latest AI-DLC eval scorecard
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
from run_evals import BM25Index  # noqa: E402


class AbetaAidlcMCP:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root
        self.registry = json.loads((root / "registry" / "repos.json").read_text(encoding="utf-8"))
        self.contract_ids = sorted(p.stem for p in (root / "contracts").glob("*.json"))
        self.graph = json.loads((root / "graph" / "ecosystem-context-graph.json").read_text(encoding="utf-8"))
        self.rag_chunks = [
            json.loads(line)
            for line in (root / "graph" / "rag-chunks.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.repo_index = BM25Index(
            self.registry["repositories"],
            lambda r: f"{r['id']} {r['repo']} {r['module']} {r['summary']} {' '.join(r['domains'])} {' '.join(r['skills'])}",
        )
        self.rag_index = BM25Index(
            self.rag_chunks,
            lambda ch: f"{ch.get('title','')} {ch.get('repo','')} {' '.join(ch.get('domains',[]))} {' '.join(ch.get('symbols',[]))} {ch.get('text','')}",
        )

    def tools_list(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "abeta_route_task",
                "description": "Route an engineering task to the right Abeta-dev repositories, skills, and mandatory 6-step grounding order.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"task": {"type": "string"}, "limit": {"type": "integer", "default": 4}},
                    "required": ["task"],
                },
            },
            {
                "name": "abeta_lookup_symbol",
                "description": "Look up exact exported symbols and file:line coordinates across all 8 Abeta-dev repositories.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}, "repo": {"type": "string"}, "limit": {"type": "integer", "default": 10}},
                    "required": ["query"],
                },
            },
            {
                "name": "abeta_check_wire_contract",
                "description": "Fetch a frozen canonical cross-repo wire contract (push-wire-v1, sdui-wire-v1, india-tax-kyc-v1, impersonation-wire-v1, or http-envelope-v1).",
                "inputSchema": {
                    "type": "object",
                    "properties": {"contract_id": {"type": "string", "enum": self.contract_ids}},
                    "required": ["contract_id"],
                },
            },
            {
                "name": "abeta_search_rag",
                "description": "Search the federated cross-repo RAG corpus (graph/rag-chunks.jsonl) using BM25 + exact-symbol boosting.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}, "limit": {"type": "integer", "default": 5}},
                    "required": ["query"],
                },
            },
            {
                "name": "abeta_ecosystem_status",
                "description": "Return canonical versions across all 8 Abeta-dev repos, federated graph metrics, and latest AI-DLC eval scorecard.",
                "inputSchema": {"type": "object", "properties": {}},
            },
        ]

    def call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "abeta_route_task":
            task = str(args.get("task", ""))
            limit = max(1, min(int(args.get("limit", 4)), 8))
            hits = self.repo_index.search(task, top_k=limit)
            return {
                "grounding_order": self.registry["grounding_order"],
                "matches": [
                    {
                        "repo": r["repo"],
                        "id": r["id"],
                        "version": r["version"],
                        "module": r["module"],
                        "skills": r["skills"],
                        "score": round(score, 3),
                    }
                    for score, r in hits
                ],
            }
        if name == "abeta_lookup_symbol":
            q = str(args.get("query", "")).strip().lower()
            repo_filter = str(args.get("repo", "")).strip().lower()
            limit = max(1, min(int(args.get("limit", 10)), 50))
            exact, partial = [], []
            for s in self.graph.get("symbols", []):
                if repo_filter and s["repo"].lower() != repo_filter:
                    continue
                sname = s["name"].lower()
                if sname == q:
                    exact.append(s)
                elif q in sname:
                    partial.append(s)
            results = (exact + partial)[:limit]
            return {"query": args.get("query"), "count": len(results), "symbols": results}
        if name == "abeta_check_wire_contract":
            cid = str(args.get("contract_id", "")).strip()
            if cid not in self.contract_ids:
                raise ValueError(f"Unknown contract_id: {cid}")
            return json.loads((self.root / "contracts" / f"{cid}.json").read_text(encoding="utf-8"))
        if name == "abeta_search_rag":
            q = str(args.get("query", ""))
            limit = max(1, min(int(args.get("limit", 5)), 20))
            hits = self.rag_index.search(q, top_k=limit)
            return {
                "query": q,
                "results": [
                    {
                        "id": ch["id"],
                        "repo": ch["repo"],
                        "version": ch["version"],
                        "title": ch["title"],
                        "url": ch["url"],
                        "score": round(score, 3),
                        "text": ch["text"][:500],
                    }
                    for score, ch in hits
                ],
            }
        if name == "abeta_ecosystem_status":
            eval_path = self.root / "evals" / "reports" / "latest-eval-report.json"
            eval_summary = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.is_file() else None
            return {
                "hub_repo": self.registry["hub_repo"],
                "hub_version": self.registry["hub_version"],
                "hub_skills": self.registry.get("hub_skills", []),
                "supported_ides": self.registry.get("supported_ides", []),
                "stats": self.graph["stats"],
                "repositories": self.graph["repositories"],
                "latest_evals": eval_summary,
            }
        raise ValueError(f"Unknown tool: {name}")

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any] | None:
        method = req.get("method")
        req_id = req.get("id")
        if method == "notifications/initialized":
            return None
        try:
            if method == "initialize":
                res = {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "abeta-aidlc-mcp", "version": self.registry["hub_version"].lstrip("v")},
                }
            elif method == "tools/list":
                res = {"tools": self.tools_list()}
            elif method == "tools/call":
                params = req.get("params") or {}
                payload = self.call_tool(params.get("name", ""), params.get("arguments") or {})
                res = {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
            return {"jsonrpc": "2.0", "id": req_id, "result": res}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(exc)}}


def main() -> int:
    srv = AbetaAidlcMCP()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        resp = srv.handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
