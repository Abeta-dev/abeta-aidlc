---
name: abeta-aidlc-grounding
description: "Enforce the Abeta-dev mandatory 6-step grounding order before reading raw source files or generating code across all 8 Abeta-dev repositories. Use whenever starting a new feature, refactor, or code review in Go, React 19, Kotlin Multiplatform, SDUI, or Observability so agents query AGENTS.md, architecture/flow/pattern docs, federated Context Graph, and MCP tools first with zero hallucinated symbols."
---

# Abeta-dev Mandatory 6-Step AI-DLC Grounding Skill

Never scan entire repositories or guess symbol signatures. Follow this deterministic 6-step protocol before writing or reviewing a single line of code:

## Step-by-Step Protocol

1. **Step 1 — Match Repo & Invariants (`AGENTS.md` / `abeta_route_task`)**
   - Call `abeta_route_task(task)` via `mcp/server.py` (or check `AGENTS.md` routing matrix) to pinpoint the exact target repositories and canonical versions (`registry/repos.json`).
2. **Step 2 — Read Architecture Docs (`docs/ARCHITECTURE.md` or `docs/architecture.md`)**
   - Verify package layering, allowed dependency DAGs, Clean Architecture boundaries, and leaf-import isolation rules.
3. **Step 3 — Read Flow Docs (`docs/FLOWS.md` or `docs/flows.md`)**
   - Trace concurrency, retry/backoff, lease fencing, SSE resume, and error-handling flows.
4. **Step 4 — Load Narrowest Domain Skill (`skills/*/SKILL.md`)**
   - Load the single narrowest skill for the task (e.g. `go-app-kit-notifications`, `react-libs-push`, `abeta-kmp-atomic`, or `abeta-aidlc-push-fullstack`).
5. **Step 5 — Pinpoint Exact Symbols via CodeGraph / Federated MCP**
   - Call `abeta_lookup_symbol(query, repo)` or `abeta_search_rag(query)` (backed by `graph/ecosystem-context-graph.json` and `graph/rag-chunks.jsonl`) to get exact `file:line` coordinates and GitHub permalinks.
   - For cross-language work, call `abeta_check_wire_contract("push-wire-v1" | "sdui-wire-v1")`.
6. **Step 6 — Targeted Source Verification Only**
   - Open raw `.go`, `.ts`, `.tsx`, `.kt`, or `.sql` files **only** at the exact coordinates from Step 5 to verify edge cases, error types, and tests before editing.

## Hard Anti-Hallucination Rules
- Never invent an exported function, struct field, or npm subpath that does not appear in `graph/ecosystem-context-graph.json` or verified source.
- Never claim a test, linter, build, or release passed unless you executed it after your final edit and observed its exit code `0`.
