# Abeta-dev AI-DLC Control Plane — Agent Instructions (`AGENTS.md`)

`Abeta-dev/abeta-aidlc` (`v0.6.6`) is the **central federated AI-DLC (AI-Driven Development Life Cycle) Control Plane** unifying all **8 active `Abeta-dev` open-source repositories** with a deterministic Context Graph, Knowledge Graph report, RAG corpus (`graph/rag-chunks.jsonl`), cross-repo wire-parity harness, reusable CI guardrails, deterministic AI-DLC evaluation suite, **11 portable AI-DLC skills**, **native configs for 8 AI IDEs/CLIs** (Codex, Claude Code, Gemini/Antigravity, Cursor, Windsurf, Copilot/VS Code, Junie, OpenCode), and a zero-dependency stdio MCP server (`mcp/server.py`).

- **Portable AI-DLC Skills (11)**: [`abeta-ecosystem`](skills/abeta-ecosystem/SKILL.md) · [`abeta-aidlc-grounding`](skills/abeta-aidlc-grounding/SKILL.md) · [`abeta-aidlc-wire-parity`](skills/abeta-aidlc-wire-parity/SKILL.md) · [`abeta-aidlc-evals-harness`](skills/abeta-aidlc-evals-harness/SKILL.md) · [`abeta-aidlc-release-protocol`](skills/abeta-aidlc-release-protocol/SKILL.md) · [`abeta-aidlc-push-fullstack`](skills/abeta-aidlc-push-fullstack/SKILL.md) · [`abeta-ruthless-pr-review`](skills/abeta-ruthless-pr-review/SKILL.md) · [`abeta-review-addon-go`](skills/abeta-review-addon-go/SKILL.md) · [`abeta-review-addon-kotlin-kmp`](skills/abeta-review-addon-kotlin-kmp/SKILL.md) · [`abeta-review-addon-react-ts`](skills/abeta-review-addon-react-ts/SKILL.md) · [`abeta-review-addon-observability`](skills/abeta-review-addon-observability/SKILL.md)
- **Multi-IDE Setup**: [`docs/IDE_AND_AI_SETUP.md`](docs/IDE_AND_AI_SETUP.md) (`.codex/config.toml`, `.mcp.json`, `.claude/`, `.gemini/settings.json`, `.agent/`, `.cursor/`, `.windsurfrules`, `.vscode/mcp.json`, `.github/agents/`, `.junie/`, `opencode.json`)
- **Federated Context Graph**: [`graph/ecosystem-context-graph.json`](graph/ecosystem-context-graph.json)
- **Knowledge Report**: [`graph/ecosystem-knowledge-report.md`](graph/ecosystem-knowledge-report.md)
- **Canonical Wire Contracts (5)**: [`contracts/push-wire-v1.json`](contracts/push-wire-v1.json) · [`contracts/sdui-wire-v1.json`](contracts/sdui-wire-v1.json) · [`contracts/india-tax-kyc-v1.json`](contracts/india-tax-kyc-v1.json) · [`contracts/impersonation-wire-v1.json`](contracts/impersonation-wire-v1.json) · [`contracts/http-envelope-v1.json`](contracts/http-envelope-v1.json)

---

## 0. Mandatory 6-Step Grounding Order (Before Any Code Generation)

Every AI coding agent (Antigravity, Claude Code, Codex, Cursor, Windsurf, Copilot) MUST follow this exact analysis order across all 8 Abeta-dev repositories:

1. **`AGENTS.md`** — Match the target repository, canonical version, domain skill, and non-negotiable truth gates.
2. **Architecture Docs** — Read `<repo>/docs/ARCHITECTURE.md` (or `docs/architecture.md`) and ADRs.
3. **Flow Docs** — Read `<repo>/docs/FLOWS.md` (or `docs/flows.md`) for request, concurrency, and failure-handling paths.
4. **Pattern Docs & Domain Skills** — Load the narrowest `<repo>/skills/*/SKILL.md` (or `skills/abeta-ecosystem/SKILL.md`).
5. **CodeGraph / Context Graph & `llms.txt`** — Query `graph/ecosystem-context-graph.json`, `llms.txt`, `<repo>/docs/CODEGRAPH.md`, or `mcp/server.py` (`abeta_lookup_symbol`) to pinpoint exact `file:line` targets.
6. **Targeted Source Reads Only for Verification** — Open raw source files solely to verify exact signatures, edge cases, and tests for the targets identified in Steps 1–5.

---

## 1. Anti-Drift Federated Control Plane Invariants

1. **Single Source of Truth**: Never hand-copy library source code or per-repo prose into `abeta-aidlc`. Each active repo owns its own `llms.txt`, CodeGraph, OpenAPI, and skills; `scripts/sync_ecosystem_graph.py` ingests them deterministically.
2. **100% Local-Path-Agnostic & Brand-Clean**: Zero machine-specific user/home filesystem paths and zero non-Abeta legacy/competitor company names may ever enter any tracked file, generated graph, or RAG chunk (enforced by `harness/check_hygiene.sh` and `.github/workflows/reusable-hygiene-gate.yml`).
3. **Mandatory Folder, File & Symbol Naming Standard**: Every directory, filename, method, function, class, interface, type, and test MUST use a purely self-explanatory domain/behavior name — zero issue/ticket/audit/phase/wave/release-patch prefixes (`GL-01`, `RL-01`, `AK02`, `AB-HR-04`, `UP-11`, `JIRA-123`, `ENG-123`, `LIN-123`, `PIN-123`, `phase19`, `wave6`, `v029`, `V030`, `V040`, `V060`) and zero non-Abeta company names. Legitimate major API/schema versions (`v1/`, `v2/`, `push-wire-v1.json`, `HashVersionV2`) and technical protocol/crypto identifiers (`SHA256`, `P256DH`, `ES256`, `HS256`, `RS256`, `H2C`, `B2B`, `S3`, `HTTP2`) remain allowed. Enforced deterministically as `HIGH` severity by `harness/ruthless_pr_audit.py` (`naming-no-tracking-prefix-{folder,file,symbol}`), `harness/check_hygiene.sh`, and `.github/workflows/reusable-hygiene-gate.yml`.
4. **Cross-Repo Wire Parity**: `contracts/push-wire-v1.json`, `contracts/sdui-wire-v1.json`, `contracts/india-tax-kyc-v1.json`, `contracts/impersonation-wire-v1.json`, and `contracts/http-envelope-v1.json` MUST pass `python3 ./harness/wire_parity_check.py --strict-parity`.
5. **AI-DLC Eval Floor**: Every PR MUST pass `python3 ./evals/run_evals.py` (`Routing >= 90%`, `RAG Recall@5 >= 95%`, `MRR >= 0.85`, `Guardrails = 100%`).
6. **Anti-Rubber-Stamp PR Review Integrity Gate**: Automated module-owner or bot checks MUST NEVER rubber-stamp a PR over open review concerns. `harness/check_pr_review_gate.py` (and `.github/workflows/reusable-pr-review-gate.yml`) deterministically fails (`exit 1`) if: (a) any non-outdated review thread is unresolved, (b) any non-bot reviewer holds active `CHANGES_REQUESTED` (not cleared by mere `COMMENTED` replies), or (c) any review on the current `headRefOid` contains blocking markers (`NEEDS FIXES`, `VERDICT: BLOCK`, `**[P0`, `**[P1`, `[BLOCKING]`) without a strictly newer non-blocking confirmation review on the exact same `headRefOid` confirming `MERGE-READY`, `LGTM`, or both `0 P0` and `0 P1`.

---

## 2. Ecosystem Routing Matrix (8 Active Repositories)

| Repository | Canonical Release | Stack / Coordinates | Primary Scope |
| :--- | :---: | :--- | :--- |
| **`Abeta-dev/go-libs`** | `v0.21.0` | Go 1.26 (`github.com/abeta-dev/go-libs`) | 70 zero-business-logic foundational Go packages (57 Depth-0 leaves) + `telemetry/otlp` submodule (incl. `phoneutil` E.164 normalization/masking, OTLP/HTTP JSON `/v1/logs` `LogExporter`/`SlogHandler`, `cache` `GetOrFetchSWR`, `budgetguard`, `admintoken`, `forwardauth`, `obsring`, `cacheepoch`, `oauthstate` `StateStore`/`SealedStore`, `runtimesettings` writable `Registry`, `fileguard` `StripImageMetadata`, `httpclient` `BatchThrottleGuard`, `pagination` `TimeIDCursor`, `urlguard`, `fieldcrypto`, `revocation`, `tokenmgr`, `impersonation`, `featureflag`, `sse.Hub`, `workerpool`, `ginmw`, `httpmw`, `ratelimit`, `piimask`, `sqlite`, `db`, `rbac`, `jwks`) |
| **`Abeta-dev/go-fintech-india`** | `v0.16.0` | Go 1.26 (`github.com/abeta-dev/go-fintech-india`) | Zero-dep Indian FinTech & statutory engine (31 files, 471 symbols, 127 golden vectors [`110` shared + `17` `tds_aggregates`]: `Money`, 0-alloc `FlexPaise`, GST/CGST Rule 35 & Sec 170, TDS 194A–194R & Form 24Q, Section `194I` `CalculateTDSWithAggregates`, 0-alloc `TDSPaymentCode`, `taxref`, 0-alloc `FinancialYear.BoundsUTCIST`, 80G/133, runway, EPF/ESIC/Gratuity, Tally XML, GSTIN/PAN/Aadhaar/IFSC/UPI, pure-stdlib `PaymentGatewayAdapter`/`RazorpayAdapter`/`CashfreeAdapter`, injectable-clock webhooks) |
| **`Abeta-dev/go-app-kit`** | `v0.24.0` | Go 1.26 (`github.com/abeta-dev/go-app-kit`) | 20 root enterprise Go packages (15 core engines + `audit/pgstore`, `outbox/pgstore`, `notifications/pgstore`, `storage/storagetest` + example) + `mongo` (sentinel-aligned `RuntimeSettingsStore`, `OAuthStateStore`, `CacheEpochStore`, `RevocationStore`, `AuditStore.ListFiltered` `From`/`To`/`Query`, `Connect` `WithTimeout`/`WithNilSliceAsEmpty`, `MetricsMonitor` `PoolClearedTotal`) & `storage/s3` submodules (`outbox/pgstore` PgBouncer safe, `pdf`, `notifications` incl. Web Push VAPID + NIST P-256 validation + FCM HTTP v1 + Direct APNs `.p8` + `PushDispatcher` recipient-TZ quiet hours + `notifications/pgstore` + Resend headers/webhooks, `HashVersionV2` UUIDv7 `audit/pgstore`, `export`, nil-safe `ScopedStore` & `storage/s3` `SupportsPresignPost`/`WithPresignURLRewriter`/R2, `scheduler`, `expirywatch`, `consent`, `dataport`, `avscan`, `linkpreview` `CachedFetcher`, `lgtmclient`, `upload`, `privacy`) |
| **`Abeta-dev/cloud-native-observability`** | `v0.7.2` | OTel + LGTM + Terraform | OTel `0.119.0` PII redaction & `url.path` tail sampling, K8s `podMonitor`/NetworkPolicy, Single-Node VPS profile, 9 Grafana 11.6 dashboards, Loki 3.4 TSDB v13, Tempo 2.7, Promtool SRE burn-rate, volume-gated RUM & serverless DB pool alerts, non-root `demo-app`, ArgoCD & Terraform |
| **`Abeta-dev/sdui-bff`** | `v0.7.1` | Go 1.26 (`github.com/abeta-dev/sdui-bff`) | Clean Architecture SDUI Domain BFF (7 verticals) + Postgres `pgx`/`fieldcrypto`/`consent`/`outbox` push store + Web Push/FCM/APNs + Notification Inbox & SSE |
| **`Abeta-dev/layout-engine`** | `v0.5.3` | Go 1.26 (`github.com/abeta-dev/layout-engine`) | Dynamic SDUI Layout Engine, rule/slotting/schedule resolver & CMS hydration |
| **`Abeta-dev/react-libs`** | `v0.39.1` | React 19 + TS (`@abeta.dev/*`, 9 npm pkgs, Next.js & Vite 5–8) | `@abeta.dev/core` (`./vite` zero-dep `abetaVitePlugin` for Vite 5–7 Rollup & Vite 8 Rolldown w/ `configEnvironment`, `./media` EXIF-stripping compressor & ThumbHash, `createDualTransportClient`, `uploadBlobToSlot`, `parseCacheEpochHeader`/`createLiveCacheInvalidator`, `createApiVersionStore`, `createSignOutStateWiper` w/ `clearOpenStoresOnBlocked`, `createScopedHeaderStore`, `parseSafeMarkdown`, template engine, `lazyWithRetry`/`useSignedUrlCache`, offline retry queue, pure validators, `0` import cycles), `ui` (`0` `@radix-ui/*` peers, 100% leaf parity: `99` zero-dep native leaves / `132` standalone UI micro-bundles in `dist/leaves/<leaf>/`, `21` optional `@base-ui/react` leaves incl. `./sidebar` with RFC 6265 `cookieName`/`cookiePath`, isolated `./input-otp`/`./resizable`/`./sonner`, native `Toast` `./toast`, `DataSheet` & localhost Vite dev PDF worker), `india` (110 golden vectors, `tds-registry`/`statutory-vectors`), `talent` (`@base-ui/react`), `auth` (`FeatureFlagProvider`, zero-dep `@abeta.dev/auth/impersonation-banner`, PKCE/`createOAuthStateStore`/`createSessionHint`, AST-verified `0` unguarded browser `process`), `analytics` (cycle-safe `PageViewTracker`, `useThrottledRoutePing`, `0` import cycles), **`push`** (W3C VAPID + optional FCM + subpath `/admin/sw.js` auto-inferred scope, `excludeScopePaths`, scope-partitioned IDB & tab isolation + SW window-client relay + `apiBaseUrl` + `preLogoutUnsubscribe` + `channelScope` + authenticated SSE w/ `onReconnect` reconciliation & leader election + Bell Inbox), `mcp` (indexed `docs/recipes/*`), `react-libs` |
| **`Abeta-dev/kmp`** | `v0.12.0` | KMP + Compose (`io.github.abeta-dev:*`, 14 Maven arts) | 12 publishable KMP modules (incl. **`:push`**) + BOM + Catalog, 37 WCAG AA Compose atoms, 21-story Wasm Storybook, Apple XCFrameworks & `Abeta-dev/kmp-spm@0.12.0` |

---

## 3. Verification Truth Gates

```bash
./harness/check_hygiene.sh
python3 ./scripts/sync_ecosystem_graph.py --mode auto --check
python3 ./harness/wire_parity_check.py --mode auto
python3 ./harness/check_pr_review_gate.py --repo Abeta-dev/<repo> --pr <number>
python3 ./evals/run_evals.py
python3 -m unittest discover -s tests -v
```
