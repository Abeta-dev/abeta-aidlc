---
description: Verify all Abeta-dev AI-DLC guardrails, wire-parity harness, evals, and MCP server
---

1. Run local-path, `llms.txt` parity, secret scan, and version lock-step check:
   `./harness/check_hygiene.sh`
2. Verify federated Context Graph freshness:
   `python3 ./scripts/sync_ecosystem_graph.py --mode auto --check`
3. Verify cross-repo wire parity (`push-wire-v1` + `sdui-wire-v1`):
   `python3 ./harness/wire_parity_check.py --mode auto`
4. Run deterministic AI-DLC evals (Routing, RAG Recall@5 & MRR, Guardrails):
   `python3 ./evals/run_evals.py`
5. Run MCP stdio JSON-RPC, skill frontmatter & IDE config unit tests:
   `python3 -m unittest discover -s tests -v`
