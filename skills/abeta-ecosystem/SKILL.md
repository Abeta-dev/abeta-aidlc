---
name: abeta-ecosystem
description: "Master cross-stack AI-DLC orchestrator skill spanning all 8 active Abeta-dev repositories (go-libs v0.25.0, go-fintech-india v0.17.0, go-app-kit v0.28.0, cloud-native-observability v0.7.2, sdui-bff v0.7.2, layout-engine v0.5.4, react-libs v0.42.0, kmp v0.13.0). Use when designing full-stack features across Go, React 19, Kotlin Multiplatform, SDUI, Push Notifications, Indian FinTech, or Observability, or when querying the federated Context Graph, MCP server, and AI-DLC eval harness."
---

# Abeta-dev Full-Stack AI-DLC Ecosystem Orchestrator

Route every cross-stack task cleanly across all 8 active `Abeta-dev` repositories without duplicating primitives or breaking cross-repo wire contracts.

## 1. Mandatory 6-Step Grounding Order
1. **`AGENTS.md`** (this hub or target repo)
2. **Architecture Docs** (`docs/ARCHITECTURE.md` / `docs/architecture.md`)
3. **Flow Docs** (`docs/FLOWS.md` / `docs/flows.md`)
4. **Domain Skill** (narrowest `<repo>/skills/*/SKILL.md`)
5. **Federated Context Graph / MCP** (`graph/ecosystem-context-graph.json`, `llms.txt`, or `python3 ./mcp/server.py`)
6. **Targeted Source Verification** (exact `file:line` reads only)

## 2. Full-Stack Routing Table

| Capability Needed | Target Repository & Coordinates | Canonical Version | Key Entrypoints / Subpaths |
| :--- | :--- | :---: | :--- |
| Go resilience (`cache` SWR `GetOrFetchSWR`, `budgetguard`), `hmacauth` (host/header canonical signing `SignHTTPRequest`/`SignCanonicalRequest`/`CanonicalHost`/`RequireHostSignature`/`SignedHeaders`/`ErrInvalidSignedHeader`), `reverseproxy` (`DefaultHeaders`/`OnErrorWithRequest`/`RouteCircuitState`/`ErrInvalidHeader`/SSE), `fileguard` (active-content PDF rejection & `WithAllowPDFActiveContent`, `StripImageMetadata`, UTF-16/BOM/active-HTML), `deltasync` (clock skew clamping & `WithStampOrigin`), `securityheaders` (OWASP `X-XSS-Protection: 0`, `WithHSTSPreload`), `oauthstate` (`StateStore`/`SealedStore`, oldest eviction), `piimask` (`ScrubMap`, `HMACClientIP`), `httpclient` (idempotent-only retries `WithIdempotentRetryOnly`, `BatchThrottleGuard`), `jwks` (HTTPS, 24h stale, RS256 `GetRSAPublicKey`), `async` (errgroup), `shutdown` (phases), `retry` (`errors.Join`), `tokenmgr` (`Seed`/`ForceRefresh`/fallback), `sqlite` (per-conn PRAGMAs/tx), `phoneutil`, Gin/stdlib `httpmw` middleware, `cacheepoch`, `admintoken`, `forwardauth`, `obsring`, `ratelimit`, `pagination`, `featureflag`, `impersonation`, `sse.Hub`, `urlguard`, `fieldcrypto`, `runtimesettings`, `revocation`, `rbac`, `telemetry/otlp` | `github.com/abeta-dev/go-libs` | `v0.25.0` | `hmacauth`, `reverseproxy`, `phoneutil`, `retry`, `circuitbreaker`, `budgetguard`, `admintoken`, `forwardauth`, `obsring`, `cacheepoch`, `impersonation`, `featureflag`, `sse`, `urlguard`, `fieldcrypto`, `fileguard`, `tokenmgr`, `jwks`, `httpclient`, `ginmw`, `httpmw`, `telemetry/otlp` |
| Indian FinTech & statutory math (31 files, 476 symbols, overflow-checked `Money` `AddChecked`/`SubChecked`/`MulChecked`/`NewMoneyFromRupeesChecked`, decimal-exact `NewMoneyFromFloat` & JSON rounding, 0-alloc `FlexPaise`, per-head half-rate CGST/SGST rounding, CGST Rule 35 & Sec 170, TDS 194A–194R, Section 194I `CalculateTDSWithAggregates`, 0-alloc ITA 2025 `TDSPaymentCode`, 0-alloc `FinancialYear.BoundsUTCIST`, 127 golden vectors, Form 24Q, `taxref`, 80G/133, runway, EPF/ESIC, Tally XML, GSTIN/strict `ValidatePAN` (`ErrInvalidPANEntityType`)/Aadhaar/IFSC/UPI, `PaymentGatewayAdapter`/`RazorpayAdapter`/`CashfreeAdapter`, injectable-clock webhooks) | `github.com/abeta-dev/go-fintech-india` | `v0.17.0` | `Money`, `AddChecked`, `FlexPaise`, `CalculateGST`, `CalculateTaxableFromInclusive`, `CalculateTDS`, `CalculateTDSWithAggregates`, `TDSPaymentCode`, `FinancialYear.BoundsUTCIST`, `DeducteeKindFromPAN`, `ValidateGSTIN`, `ValidatePAN`, `WriteTallyVouchersXML`, `NewRazorpayAdapter`, `NewCashfreeAdapter`, `ValidateCashfreeWebhookAt` |
| Go transactional outbox (`RelayConfig.Now`/`BackoffFunc`/PgBouncer & savepoint-safe `pgstore`), GST PDFs (loopback-sandboxed & JS/network disabled by default w/ `WithNetworkAccess`/`WithJavaScript`), multi-channel notifications (Web Push VAPID w/ NIST P-256, `SanitizePushAssetURL`, FCM HTTP v1 `webpush.notification`/token error propagation, Direct APNs `.p8`, `DispatchWithOptions`, `notifications/pgstore`, Resend headers/webhooks), `HashVersionV2` + opt-in `HashVersionV3` keyed HMAC hash chain (`WithHashKey`/`VerifyChainV3`/`VerifyChainAcrossEpochsWithKeys`) UUIDv7 audit, CSV, presigned/S3/R2 storage + nil-safe `ScopedStore`/`SupportsPresignPost`, `mongo` (`PushDeviceStore`, `ServerClockLeaseStore`, sentinel-aligned stores, `AuditFilter`, `Connect`, `MetricsMonitor`) & `storage/s3` submodules, `scheduler` (`ServerClockLeaseStore`), `expirywatch` (`WarnWindow`/`EvaluateByCategory`/`UpcomingWithin`), `consent` (`HMACIP`, deprecated `HashIP`), `dataport`, `avscan` (`Result.FailedOpen`), `linkpreview`, `lgtmclient`, staged `upload`, DPDP/GDPR `privacy` | `github.com/abeta-dev/go-app-kit` | `v0.28.0` | `audit` (`HashVersionV3`, `WithHashKey`), `notifications.{NewWebPushSender,NewFCMSender,NewAPNSSender,NewPushDispatcher,ValidateWebPushSubscription,SanitizePushAssetURL}`, `notifications/pgstore`, `outbox/pgstore`, `audit/pgstore`, `pdf`, `consent`, `expirywatch`, `avscan`, `scheduler`, `export`, `storage/s3`, `mongo`, `dataport`, `linkpreview`, `lgtmclient`, `upload`, `privacy` |
| Runtime SDUI Domain BFF (7 verticals; `go-libs@v0.24.0`, `go-app-kit@v0.27.0`, `pgx/v5@v5.14.0`) + Postgres `pgx`/`fieldcrypto`/`outbox` push store + Notification Inbox & SSE stream | `github.com/abeta-dev/sdui-bff` | `v0.7.2` | `/api/v1/push/*`, `/api/v1/notifications/*`, `/api/v1/notifications/stream`, `pushstore.PGStore` |
| Dynamic SDUI CMS (`go-libs@v0.24.0`, `pgx/v5@v5.14.0`), rule/slotting/schedule hydration | `github.com/abeta-dev/layout-engine` | `v0.5.4` | `/api/v1/screens/:slug` |
| React 19 Core/UI for Next.js (Public/SEO/RSC) & Vite 5–8 (Internal/SSO SPA) (`./vite` `abetaVitePlugin` w/ `configEnvironment`, `formatMinorCurrency` Node 22 ICU fix, pure-annotated validators/`xlsx-writer`, `./media`, `createDualTransportClient`, `uploadBlobToSlot`, `parseCacheEpochHeader`/`createLiveCacheInvalidator`, `createSignOutStateWiper` open-store fallback, `parseSafeMarkdown`, idempotent `toEpochMs`, `dwell-tracker` pageshow recovery, LIFO Escape stack, `0` `@radix-ui/*` peers, 100% leaf parity: `99` zero-dep native leaves / `132` standalone UI micro-bundles in `dist/leaves/<leaf>/`, `/* @__PURE__ */` tree-shakeable barrel `<40 KB`, `ImageViewer` fail-closed URL validation, `ProofOfWorkCertificate` opt-in `verified` default `false`, `21` optional `@base-ui/react` leaves incl. `./sidebar`, native `./toast`, `DataSheet`, `PdfViewer`), India (per-head half-rate CGST/SGST split, fail-closed `generateUpiPayUri` positive amount/VPA, 110 golden vectors), Talent (`@base-ui/react`, externalized `ProofOfWorkCertificate` + Vitest/axe suite), Auth (`FeatureFlagProvider`, `@abeta.dev/auth/impersonation-banner`, PKCE/`createOAuthStateStore`/`createSessionHint`, AST `0` unguarded browser `process`), Analytics (consent-gated `AnalyticsProvider`, fail-closed GA4 Consent Mode v2 default `"denied"` in `loadGtagScript` & `FirebaseAnalyticsAdapter`, `defineAnalyticsTaxonomy`, `observeWebVitals`, `createErrorBoundaryReporter`, W3C `traceparent`, `0` import cycles), Push (W3C VAPID + FCM + FCM SW `webpush.notification`/`fcm_options.link` parity + SVG/action/clickPath hardening + subpath `/admin/sw.js`, `excludeScopePaths`, scope-partitioned IDB, SW relay, `preLogoutUnsubscribe`, authenticated SSE w/ `onReconnect`, Leader Election & Bell Inbox), MCP (strict package-relative bundled knowledge loading) | `@abeta.dev/*` (`Abeta-dev/react-libs`, 9 pkgs) | `v0.42.0` | `@abeta.dev/core` (`.`, `./media`, `./vite`, `./hooks`), `@abeta.dev/ui/<leaf>`, `@abeta.dev/india`, `@abeta.dev/push` (`.`, `./fcm`, `./sw`, `./react`), `@abeta.dev/auth` (`.`, `./core`, `./impersonation-banner`), `@abeta.dev/analytics`, `@abeta.dev/mcp` |
| Kotlin Multiplatform & Compose Multiplatform (Android, iOS, macOS, watchOS, JVM, WasmJS): `:push`, 37 WCAG AA atoms, SDUI, Storybook, XCFrameworks, `bff@v0.11.4`, LWW clock-skew clamping, `X-Cache-Epoch` + `KtorHttpTransport`, `SecretScrubber`, `kotlinx-datetime 0.9.1` | `io.github.abeta-dev:*` (`Abeta-dev/kmp` + `kmp-spm@0.13.0`, 14 Maven arts) | `v0.13.0` | `io.github.abeta-dev:bom:0.13.0`, `:push` (`PushCoordinator`), `:ui-atoms` (`UiPushPermissionBanner`, `UiNotificationPreferencesCard`, `UiNotificationInboxRow`) |
| OpenTelemetry Collector 0.119.0 PII redaction & `url.path` tail sampling, Prometheus burn-rate SLO, volume-gated RUM & serverless DB pool alerts, 9 Grafana 11.6 dashboards, Loki 3.4/Tempo 2.7, K8s `podMonitor`/NetworkPolicy, ArgoCD, Terraform | `Abeta-dev/cloud-native-observability` | `v0.7.2` | `deploy/single-node-vps`, `dashboards/`, `alerts/` |

## 3. Companion Cross-Repo AI-DLC Skills in This Hub
- `skills/abeta-aidlc-grounding/SKILL.md` — Mandatory 6-step grounding & zero-hallucination MCP lookup order.
- `skills/abeta-aidlc-wire-parity/SKILL.md` — Contract-first evolution (`push-wire-v1`, `sdui-wire-v1`, `india-tax-kyc-v1`, `impersonation-wire-v1`, `http-envelope-v1`) across Go, TypeScript & Kotlin.
- `skills/abeta-aidlc-evals-harness/SKILL.md` — Authoring & running deterministic Routing, RAG & Guardrail evals.
- `skills/abeta-aidlc-release-protocol/SKILL.md` — Full PR review, `/impeccable`, docs/CodeGraph, SemVer tag & multi-registry release protocol.
- `skills/abeta-aidlc-push-fullstack/SKILL.md` — End-to-end Push Notifications (VAPID, FCM v1, APNs `.p8`) & SSE Inbox wiring.
- `skills/abeta-ruthless-pr-review/SKILL.md` + stack addons (`go`, `kotlin-kmp`, `react-ts`, `observability`) — Zero-leniency static & AI PR review harness; Pillar 8 enforces the lessons in [`docs/LESSONS_LEARNED.md`](../../docs/LESSONS_LEARNED.md) (secure defaults, claims backed by tests, docs updated in the same PR).

## 4. Running Cross-Repo Guardrails, Evals & MCP

```bash
# Rebuild federated graph from sibling workspace or remote GitHub
python3 ./scripts/sync_ecosystem_graph.py --mode auto

# Verify cross-repo wire parity (all 5 frozen wire contracts)
python3 ./harness/wire_parity_check.py --mode auto

# Stale sibling versions in docs, llms files and workflow pins
python3 ./harness/check_docs_drift.py --mode auto

# Run deterministic AI-DLC evals (routing, RAG Recall@5 & MRR, adversarial guardrails)
python3 ./evals/run_evals.py --write-report

# Start zero-dependency stdio MCP server
python3 ./mcp/server.py
```
