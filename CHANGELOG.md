# Changelog

All notable changes to **`Abeta-dev/abeta-aidlc`** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-16

### Added
- **Federated Ecosystem Registry & Canonical Cross-Repo Contracts**:
  - Added single-source-of-truth ecosystem manifest (`registry/repos.json`) tracking all 8 active `Abeta-dev` repositories (`go-libs@v0.11.0`, `go-fintech-india@v0.9.0`, `go-app-kit@v0.12.0`, `cloud-native-observability@v0.6.0`, `sdui-bff@v0.7.0`, `layout-engine@v0.5.2`, `react-libs@v0.26.0`, `kmp@v0.12.0` + `kmp-spm@0.12.0`) and 6 cross-repo architectural bridges.
  - Froze canonical cross-repo wire contracts in `contracts/push-wire-v1.json` and `contracts/sdui-wire-v1.json`.
- **Deterministic Federated Context Graph, Knowledge Report & RAG Corpus (`scripts/sync_ecosystem_graph.py`)**:
  - Generates 100% local-path-agnostic `graph/ecosystem-context-graph.json`, `graph/ecosystem-knowledge-report.md`, `graph/rag-chunks.jsonl`, `llms.txt` ↔ `docs/llms.txt`, and `llms-full.txt` across all 8 repositories in `--mode local`, `--mode remote`, or `--mode auto`.
- **Cross-Repo Wire-Parity, Drift & Hygiene Guardrail Harness (`harness/`)**:
  - Added `harness/wire_parity_check.py` verifying `push-wire-v1` (5 transports, 6 platforms, 4,096 B ceiling across Go, TypeScript & Kotlin) and `sdui-wire-v1` (23 snippets, 18 actions, 37 Compose atoms, 12 KMP modules).
  - Added `harness/check_ecosystem_drift.py` verifying live GitHub Releases and public registries (`proxy.golang.org`, `registry.npmjs.org`, `repo1.maven.org`, `Abeta-dev/kmp-spm`).
  - Added Bash 3.2-compatible `harness/check_hygiene.sh` enforcing version lock-step, `llms.txt` ↔ `docs/llms.txt` parity, zero hardcoded local paths, and secret hygiene.
- **Deterministic AI-DLC Evaluation Suite (`evals/`)**:
  - Added 3 evaluation datasets (`routing_evals.json`, `rag_retrieval_evals.json`, `guardrail_evals.json` — 44 total test cases) and `evals/run_evals.py` asserting Routing >= 90%, RAG Recall@5 >= 95%, MRR >= 0.85, and Guardrail Precision/Recall = 100%.
- **Zero-Dependency Federated Ecosystem MCP Server (`mcp/server.py`) & Automated Tests (`tests/test_mcp_and_harness.py`)**:
  - Implemented JSON-RPC 2.0 stdio MCP server exposing `abeta_route_task`, `abeta_lookup_symbol`, `abeta_check_wire_contract`, `abeta_search_rag`, and `abeta_ecosystem_status`.
- **Master Orchestrator Skill, Reusable CI Workflows & `/impeccable` Control Plane Portal**:
  - Added `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `skills/abeta-ecosystem/SKILL.md`, `docs/{ARCHITECTURE,FLOWS,PATTERNS,AIDLC_METHODOLOGY}.md`, `docs/site/index.html` (`0` `/impeccable` findings), CI/nightly/Pages/release workflows, and `.github/workflows/reusable-hygiene-gate.yml`.
