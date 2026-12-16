---
name: abeta-aidlc-evals-harness
description: "Author, run, and audit deterministic AI-DLC evaluation suites (Routing Evals, RAG Recall@5 & MRR Evals, and Adversarial Guardrail Evals) and live 8-repo release/registry drift checks in Abeta-dev/abeta-aidlc. Use whenever adding a new repository, skill, package, wire contract, or guardrail rule."
---

# Abeta-dev AI-DLC Evals & Drift Harness Skill

Every addition to the Abeta-dev ecosystem must be backed by measurable eval coverage so agent routing, RAG retrieval, and security/hygiene guardrails never regress silently.

## 1. Three Deterministic Eval Suites (`evals/datasets/`)
1. **Routing Evals (`routing_evals.json`, gate `>= 90%`)**:
   - Multi-repo user tasks asserting the BM25 ecosystem router surfaces all `expected_repos` in top-4 results and records `expected_skills` + `forbidden_patterns`.
2. **RAG Retrieval Evals (`rag_retrieval_evals.json`, gate `Recall@5 >= 95%`, `MRR >= 0.85`)**:
   - Queries across all 8 repos verifying both top-5 RAG chunk recall AND exact zero-hallucination symbol existence inside `graph/ecosystem-context-graph.json`.
3. **Adversarial Guardrail Evals (`guardrail_evals.json`, gate `100%`)**:
   - Paired positive (`expect_block: true`) and negative (`expect_block: false`) vectors for local-path leaks, open-redirect `clickPath`, React barrel `@abeta.dev/ui` leaks, PEM/token secret leaks, and `> 4096 B` push payload overflows.

## 2. Commands
```bash
# Run all 3 eval suites and update reports/latest-eval-report.{json,md}
python3 ./evals/run_evals.py --write-report

# Check live GitHub Releases & public registries (Go Proxy, npm, Maven Central, SwiftPM)
GITHUB_TOKEN="$GH_TOKEN" python3 ./harness/check_ecosystem_drift.py

# Run MCP stdio JSON-RPC, IDE config & skill frontmatter tests
python3 -m unittest discover -s tests -v
```
