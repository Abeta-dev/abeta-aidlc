# System Architecture — `Abeta-dev/abeta-aidlc` (`v0.6.13`)

> **Step 2 of the Mandatory 6-Step Grounding Order** (`AGENTS.md` → **`docs/ARCHITECTURE.md`** → `docs/FLOWS.md` → `skills/abeta-ecosystem/SKILL.md` → `graph/ecosystem-context-graph.json` → targeted source verification).

`Abeta-dev/abeta-aidlc` is designed as a **Zero-Drift Federated AI-DLC Control Plane** spanning all 8 active `Abeta-dev` repositories.

---

## 1. Federated Topology

```mermaid
flowchart TB
    subgraph UPSTREAM["8 Single-Source-of-Truth Abeta-dev Repositories"]
        GL["go-libs (v0.26.0)"]
        GF["go-fintech-india (v0.18.0)"]
        GA["go-app-kit (v0.29.0)"]
        CNO["cloud-native-observability (v0.8.0)"]
        BFF["sdui-bff (v0.8.0)"]
        LE["layout-engine (v0.5.4)"]
        RL["react-libs (v0.43.0)"]
        KMP["kmp (v0.14.0) + kmp-spm"]
    end

    subgraph HUB["Abeta-dev/abeta-aidlc Control Plane (v0.6.13)"]
        REG["registry/repos.json\n+ contracts/*.json"]
        SYNC["scripts/sync_ecosystem_graph.py\n(local or remote HTTPS)"]
        GRAPH["graph/\necosystem-context-graph.json\nrag-chunks.jsonl\necosystem-knowledge-report.md"]
        HARNESS["harness/\nwire_parity_check.py\ncheck_ecosystem_drift.py\ncheck_docs_drift.py\ncheck_hygiene.sh"]
        EVALS["evals/run_evals.py\n(Routing + RAG + Guardrails)"]
        MCP["mcp/server.py\n(JSON-RPC 2.0 stdio)"]
        PORTAL["docs/site/index.html\n(GitHub Pages)"]
    end

    UPSTREAM --> SYNC
    REG --> SYNC
    SYNC --> GRAPH
    GRAPH --> EVALS
    GRAPH --> MCP
    REG --> HARNESS
    UPSTREAM --> HARNESS
    GRAPH --> PORTAL
    EVALS --> PORTAL
```

## 2. Core Architectural Principles

1. **Zero Source Duplication (Anti-Drift)**: Upstream repositories own their code, tests, `llms.txt`, CodeGraph, and domain skills. `abeta-aidlc` stores only declarative pointers (`registry/repos.json`), frozen cross-repo wire contracts (`contracts/*.json`), and deterministically synced graph/RAG artifacts.
2. **Dual-Mode Execution (`local` / `remote` / `auto`)**: Every sync and parity tool works offline against sibling local checkouts during multi-repo development *and* online via raw GitHub HTTPS inside CI / nightly jobs.
3. **Zero External Runtime Dependencies**: All scripts, harness checks, BM25 RAG evaluator, and stdio MCP server run purely on Python 3.10+ stdlib so supply-chain surface is minimal and startup is instantaneous.
4. **Local-Path-Agnostic Guarantee**: Every generated JSON, JSONL, and Markdown file uses repository-relative paths and canonical `https://github.com/Abeta-dev/...` links — zero machine-specific filesystem paths.
