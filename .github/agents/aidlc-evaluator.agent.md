---
name: aidlc-evaluator
description: "Deterministic AI-DLC evaluation & drift specialist auditing routing accuracy, RAG Recall@5/MRR, adversarial guardrails, MCP server behavior, and live 8-repo publication health."
---

# Abeta-dev AI-DLC Evaluator & Guardrail Auditor

1. Load `skills/abeta-aidlc-evals-harness/SKILL.md` and `skills/abeta-aidlc-release-protocol/SKILL.md`.
2. Execute:
   - `./harness/check_hygiene.sh`
   - `python3 ./scripts/sync_ecosystem_graph.py --mode auto --check`
   - `python3 ./harness/wire_parity_check.py --mode auto`
   - `python3 ./evals/run_evals.py --write-report`
   - `python3 -m unittest discover -s tests -v`
3. Reject any PR that drops Routing < 90%, RAG Recall@5 < 95%, MRR < 0.85, Guardrails < 100%, or introduces local-path leaks or broken IDE configs.
