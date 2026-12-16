# AI-DLC (AI-Driven Development Life Cycle) Methodology

`Abeta-dev/abeta-aidlc` operationalizes the **AI-DLC** engineering lifecycle across a polyglot open-source ecosystem:

1. **Inception & Contract Freezing**: Architecture specs and machine-readable wire contracts (`contracts/*.json`) are reviewed and frozen before coding begins.
2. **Grounded Construction**: Coding agents follow the fixed 6-step grounding order backed by AST CodeGraphs, federated RAG chunks (`graph/rag-chunks.jsonl`), and the deterministic MCP server (`mcp/server.py`).
3. **Automated Multi-Gate Verification**: Every repository runs deterministic truth gates (coverage floors, `-race`, `attw`, `BCV apiCheck`, `golangci-lint`, ESLint/Detekt, `/impeccable` `0`-finding UI audits, `gitleaks`/TruffleHog, CodeQL), while `abeta-aidlc` enforces cross-repo wire parity and live registry drift.
4. **Continuous Evaluation (`evals/`)**: Routing accuracy, RAG retrieval quality (`Recall@5` & `MRR`), and adversarial guardrail catch-rates are measured on every PR so ecosystem knowledge never degrades silently as new packages and modules ship.
