# Abeta-dev AI-DLC Control Plane (`abeta-aidlc` · `v0.6.13`)

**Federated Context Graph, Knowledge Graph, Cross-Repo Wire-Parity Harness (5 frozen contracts), Reusable Guardrails, Deterministic AI-DLC Evals, 11 Portable Cross-Repo Skills, Multi-IDE Support (8 AI IDEs/CLIs), and Zero-Dependency MCP Server** unifying all **8 active `Abeta-dev` open-source repositories**.

- **Interactive Portal & Graph Explorer**: [`abeta-dev.github.io/abeta-aidlc`](https://abeta-dev.github.io/abeta-aidlc/)
- **Multi-IDE & Multi-Agent Setup Guide**: [`docs/IDE_AND_AI_SETUP.md`](docs/IDE_AND_AI_SETUP.md) (Codex, Claude Code, Gemini/Antigravity, Cursor, Windsurf, Copilot/VS Code, Junie, OpenCode)
- **AI Agent Entrypoints**: [`AGENTS.md`](AGENTS.md) · [`CLAUDE.md`](CLAUDE.md) · [`GEMINI.md`](GEMINI.md) · [`llms.txt`](llms.txt) · [`llms-full.txt`](llms-full.txt)
- **Portable AI-DLC Skills (11)**: [`skills/abeta-ecosystem/SKILL.md`](skills/abeta-ecosystem/SKILL.md) · [`abeta-aidlc-grounding`](skills/abeta-aidlc-grounding/SKILL.md) · [`abeta-aidlc-wire-parity`](skills/abeta-aidlc-wire-parity/SKILL.md) · [`abeta-aidlc-evals-harness`](skills/abeta-aidlc-evals-harness/SKILL.md) · [`abeta-aidlc-release-protocol`](skills/abeta-aidlc-release-protocol/SKILL.md) · [`abeta-aidlc-push-fullstack`](skills/abeta-aidlc-push-fullstack/SKILL.md)
- **Latest AI-DLC Eval Scorecard**: [`evals/reports/latest-eval-report.md`](evals/reports/latest-eval-report.md)

---

## Why a Federated AI-DLC Control Plane?

When an engineering ecosystem spans **Go 1.26 backend libraries**, **Indian FinTech statutory engines**, **React 19 TypeScript packages**, **Kotlin Multiplatform + Compose Multiplatform**, **Server-Driven UI**, and **OpenTelemetry/LGTM observability**, individual repo docs alone cannot prevent:
- **Cross-repo wire drift** (e.g. a new push transport like `apns_ios` added in Go but missed in TypeScript or Kotlin).
- **Agent hallucinations & primitive reinvention** (an AI agent writing a custom retry loop, barrel-importing `@abeta.dev/ui`, or picking deprecated `WkhtmlRenderer`).
- **Stale context & local-path leakage** across RAG indexes and knowledge graphs.

`Abeta-dev/abeta-aidlc` solves this without duplicating source code: each library remains the single source of truth for its own `llms.txt`, AST CodeGraph, OpenAPI, and skills, while this hub **federates, verifies, evaluates, and serves** them through one zero-dependency control plane.

---

## Active Ecosystem Matrix (`registry/repos.json`)

| Repository | Canonical Release | Stack / Registry | Scope |
| :--- | :---: | :--- | :--- |
| [`Abeta-dev/go-libs`](https://github.com/Abeta-dev/go-libs) | **`v0.26.0`** | Go 1.26 (`proxy.golang.org`) | 70 zero-business-logic foundational Go packages (57 Depth-0 leaves) + `telemetry/otlp` submodule (`hmacauth` host/header canonical signing `SignHTTPRequest`/`SignCanonicalRequest`/`CanonicalHost`/`RequireHostSignature`/`SignedHeaders`/`ErrInvalidSignedHeader`, `reverseproxy` `DefaultHeaders`/`OnErrorWithRequest`/`RouteCircuitState`/`ErrInvalidHeader`/SSE, `fileguard` PDF active-content rejection, `deltasync` clock-skew clamping, `securityheaders` OWASP `X-XSS-Protection: 0`, `oauthstate` oldest eviction, `piimask` `ScrubMap`/`HMACClientIP`, `httpclient` idempotent-only retries, `jwks` HTTPS/24h stale/RS256, `async` errgroup cancel, `shutdown` phases, `retry` `errors.Join`, `tokenmgr` fallback, `sqlite` per-conn PRAGMAs, `100.0%` coverage) |
| [`Abeta-dev/go-fintech-india`](https://github.com/Abeta-dev/go-fintech-india) | **`v0.18.0`** | Go 1.26 (`proxy.golang.org`) | 31 Indian statutory & FinTech domain files (`479` symbols, `127` golden vectors, overflow-checked `Money`, decimal-exact `NewMoneyFromFloat`, strict `ValidatePAN` `ErrInvalidPANEntityType`, per-head half-rate CGST/SGST rounding, `FlexPaise`, `RazorpayAdapter`/`CashfreeAdapter`, `ValidateCashfreeWebhookAt`, `FinancialYear.BoundsUTCIST`, `CalculateTDSWithAggregates`, `0 allocs/op` `TDSPaymentCode`, `100.0%` coverage) |
| [`Abeta-dev/go-app-kit`](https://github.com/Abeta-dev/go-app-kit) | **`v0.29.0`** | Go 1.26 (`proxy.golang.org`) | 20 root enterprise Go packages (15 core engines + `audit`/`outbox`/`notifications` pgstore adapters, `storagetest` + example) + `mongo` & `storage/s3` submodules (`audit` `HashVersionV3` keyed HMAC hash chain `WithHashKey`/`VerifyChainV3`/`VerifyChainAcrossEpochsWithKeys`, root pins `go-libs@v0.24.0`/`go-fintech-india@v0.17.0`/`pgx/v5@v5.14.0`, `pdf` SSRF loopback proxy & CSP JS/network disabled by default, `expirywatch` `WarnWindow`/`EvaluateByCategory`/`UpcomingWithin`, `avscan` `FailedOpen`, `consent` `HMACIP`, `scheduler` & `mongo.LeaseStore` `ServerClockLeaseStore`, `notifications` FCM JWT error propagation/`SanitizePushAssetURL`/`notifications/pgstore`, `mongo.PushDeviceStore`, `privacy` value redaction & budget truncation, `outbox` `RelayConfig.Now`, `100.0%` coverage) |
| [`Abeta-dev/cloud-native-observability`](https://github.com/Abeta-dev/cloud-native-observability) | **`v0.8.0`** | OTel + LGTM + Terraform | OTel `0.119.0` PII redaction & `url.path` tail sampling, Single-Node VPS LGTM, 9 Grafana dashboards, SRE burn-rate, volume-gated RUM & serverless DB pool SLO alerts |
| [`Abeta-dev/sdui-bff`](https://github.com/Abeta-dev/sdui-bff) | **`v0.8.0`** | Go 1.26 (`proxy.golang.org`) | Clean Architecture SDUI Domain BFF (7 verticals; `go-libs@v0.24.0`, `go-app-kit@v0.27.0`, `pgx/v5@v5.14.0`) + Postgres `pgx`/`fieldcrypto`/`consent`/`outbox` Push & SSE Inbox |
| [`Abeta-dev/layout-engine`](https://github.com/Abeta-dev/layout-engine) | **`v0.5.4`** | Go 1.26 (`proxy.golang.org`) | Dynamic SDUI CMS (`go-libs@v0.24.0`, `pgx/v5@v5.14.0`), targeting rules, slotting & schedule hydration |
| [`Abeta-dev/react-libs`](https://github.com/Abeta-dev/react-libs) | **`v0.43.0`** | React 19 + TS (`npm`, 9 pkgs, Next.js & Vite 5–8) | `@abeta.dev/{core,ui,india,talent,auth,analytics,push,mcp,react-libs}` (`0` `@radix-ui/*` peers, 100% leaf parity: `99` zero-dep native leaves / `132` standalone UI micro-bundles, `/* @__PURE__ */` tree-shakeable barrel `<40 KB`, `ImageViewer` URL hardening, `ProofOfWorkCertificate` opt-in `verified`, GA4 Consent Mode v2 default `"denied"` & `FirebaseAnalyticsAdapter`, per-head half-rate CGST/SGST & positive-amount/VPA `generateUpiPayUri`, `formatMinorCurrency` Node 22 ICU fix, strict package-relative `@abeta.dev/mcp`, FCM SW `webpush.notification` parity, `0` import cycles, AST `0` unguarded browser `process`, `110` India golden vectors, Sigstore provenance) |
| [`Abeta-dev/kmp`](https://github.com/Abeta-dev/kmp) | **`v0.14.0`** | KMP + Compose (`kmp-spm@0.14.0`, `bff@v0.12.0`, Maven Central `0.12.0` -> `0.14.0` on `2027-01-01` quota reset) | 12 publishable KMP modules (incl. `:push`), 37 WCAG AA Compose atoms, 21-story Wasm Storybook, Apple XCFrameworks, LWW clock-skew clamping, `X-Cache-Epoch` + `KtorHttpTransport`, `SecretScrubber` credential redaction, `kotlinx-datetime 0.9.1` |

---

## Quickstart (Zero External Dependencies — Python 3.10+ Stdlib Only)

```bash
# 1. Sync federated Context Graph, Knowledge Report, RAG JSONL & unified llms*.txt
python3 ./scripts/sync_ecosystem_graph.py --mode auto

# 2. Verify cross-repo wire parity (all 5 frozen contracts)
python3 ./harness/wire_parity_check.py --mode auto

# 3. Verify live GitHub Releases & public registry parity (Go Proxy / npm / Maven Central / SwiftPM)
python3 ./harness/check_ecosystem_drift.py

# 3b. Report stale sibling-version mentions in each repo's docs & agent instructions
python3 ./harness/check_docs_drift.py --mode remote

# 4. Run deterministic AI-DLC Evals (Routing, RAG Recall@5 & MRR, Adversarial Guardrails)
python3 ./evals/run_evals.py --write-report

# 5. Run hygiene, path-leak & MCP unit tests
./harness/check_hygiene.sh
python3 -m unittest discover -s tests -v

# 6. Install all 11 portable AI-DLC skills into Codex, Claude Code, Gemini, Antigravity, or Cursor
./scripts/install_skills.sh all

# 7. Connect any MCP-compatible IDE/Agent to the Federated Ecosystem MCP Server
python3 ./mcp/server.py
```

---

## Repository Layout

```text
abeta-aidlc/
├── registry/repos.json                 # Single declarative manifest of all 8 active Abeta-dev repos & bridges
├── contracts/
│   ├── push-wire-v1.json               # Frozen Push & Inbox wire contract across Go, TS & KMP
│   ├── sdui-wire-v1.json               # Frozen SDUI v1 wire contract across KMP, sdui-bff & layout-engine
│   ├── india-tax-kyc-v1.json           # Frozen India Tax (TDS/CGST Rule 35) & KYC (GSTIN/PAN/UPI/IST) contract
│   ├── impersonation-wire-v1.json      # Frozen RFC 8693 Impersonation wire contract across go-libs & react-libs
│   └── http-envelope-v1.json           # Frozen HTTP headers & opaque 500 error envelope contract
├── graph/
│   ├── ecosystem-context-graph.json    # Federated multi-repo Context Graph (nodes, edges & file:line symbols)
│   ├── ecosystem-knowledge-report.md   # Architectural hub & cross-repo bridge summary
│   └── rag-chunks.jsonl                # Embedding-ready cross-repo RAG corpus
├── harness/
│   ├── wire_parity_check.py            # Automated Go <-> TypeScript <-> Kotlin contract verifier
│   ├── check_ecosystem_drift.py        # Live GitHub Release & public registry drift detector
│   ├── check_docs_drift.py             # Stale sibling-version mentions in each repo's docs (see docs/LESSONS_LEARNED.md)
│   ├── ruthless_pr_audit.py            # Deterministic static SOLID/DRY/security/perf/brand/naming PR auditor
│   ├── ruthless_security_rules.py      # Extended Go, React/TS, Push, Docker, K8s & OTel security rules
│   ├── ruthless_ai_review.py           # Centralized fork-safe brutal multi-chunk AI PR reviewer (GitHub Models + BYOK)
│   ├── check_pr_review_gate.py         # Anti-rubber-stamp PR review & unresolved-thread integrity gate
│   └── check_hygiene.sh                # Local-path, secret, brand, naming, llms.txt & version lock-step gate
├── evals/
│   ├── datasets/                       # Routing (12), RAG Retrieval (20) & Adversarial Guardrail (12) datasets
│   ├── run_evals.py                    # Deterministic AI-DLC eval runner with strict CI gates
│   └── reports/                        # Generated latest-eval-report.{json,md}
├── mcp/server.py                       # Pure-stdlib JSON-RPC 2.0 stdio MCP server (5 grounding tools)
├── scripts/sync_ecosystem_graph.py     # Local/remote federated graph & llms*.txt builder
├── skills/abeta-ecosystem/SKILL.md     # Portable master Agent Skill across all 8 repos
├── docs/                               # Architecture, Flows, Patterns, AI-DLC Methodology & GitHub Pages portal
└── .github/workflows/                  # CI Quality Gate, Nightly Drift Sync, Pages Deploy, Release & Reusable Gate
```
