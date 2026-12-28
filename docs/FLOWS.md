# End-to-End AI-DLC Flows — `Abeta-dev/abeta-aidlc` (`v0.6.10`)

## 1. Agent Grounding & Code-Generation Flow
1. Agent receives a cross-stack engineering request (e.g., *"Add real-time push alerts for GST invoice approvals across Go, React, and KMP"*).
2. Agent calls `abeta_route_task` (or reads `AGENTS.md` + `skills/abeta-ecosystem/SKILL.md`) to identify exact target repositories (`go-app-kit`, `sdui-bff`, `react-libs`, `kmp`).
3. Agent calls `abeta_check_wire_contract("push-wire-v1")` to lock exact JSON field names, enums (`web_vapid`, `fcm_*`, `apns_ios`), and security invariants (4,096 B limit, SSRF allowlist, relative `clickPath`).
4. Agent calls `abeta_lookup_symbol` / `abeta_search_rag` to pinpoint exact `file:line` coordinates (`NewAPNSSender`, `PGStore`, `PushClient`, `PushCoordinator`) instead of scanning whole repositories.
5. Agent reads only targeted source files to verify exact signatures before generating edits.

## 2. Continuous Drift & Wire-Parity Enforcement Flow
1. Upstream repository merges a release PR and pushes an annotated tag (`vX.Y.Z`).
2. `abeta-aidlc` updates `registry/repos.json` (or runs nightly via `.github/workflows/nightly-sync.yml`).
3. `scripts/sync_ecosystem_graph.py` refreshes `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, and `llms*.txt`.
4. `harness/wire_parity_check.py` verifies `push-wire-v1`, `sdui-wire-v1`, `india-tax-kyc-v1`, `impersonation-wire-v1`, and `http-envelope-v1` across Go, TypeScript, and Kotlin sources.
5. `evals/run_evals.py` grades Routing, RAG Recall@5 / MRR, and Adversarial Guardrails.
6. `pages.yml` deploys the updated portal, graph artifacts, and `llms.txt` to GitHub Pages.
