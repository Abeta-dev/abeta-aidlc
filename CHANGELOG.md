# Changelog

All notable changes to **`Abeta-dev/abeta-aidlc`** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.6.13] - 2026-12-29

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`7,139` symbols, `215` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org`, `registry.npmjs.org`, GitHub Releases, GitHub Packages & `Abeta-dev/kmp-spm`):
    - `Abeta-dev/go-libs`: `v0.25.0` → **`v0.26.0`** (and `telemetry/otlp/v0.26.0`; `70` root packages / `57` Depth-0 leaves, `2,034` indexed symbols [`1,958` root + `76` `telemetry/otlp`], `100.0%` coverage — `fileguard` PDF `/ObjStm` decompression & active-content rejection hardening, idempotency TTL/lock hardening, `hmacauth`/`deltasync` security defaults, and `pgx/v5 v5.14.0`).
    - `Abeta-dev/go-fintech-india`: `v0.17.0` → **`v0.18.0`** (`31` domain files, `479` exported AST symbols [`283` CodeGraph top-level entries], `127` golden vectors, `100.0%` coverage — `ParseINRExact` and MCA Schedule III `AgingReport` hardening).
    - `Abeta-dev/go-app-kit`: `v0.28.0` → **`v0.29.0`** (and `mongo/v0.29.0`, `storage/s3/v0.29.0`; `20` root packages + `2` submodules, `18` domain skills, `1,267` indexed symbols [`1,013` root + `190` `mongo` + `64` `storage/s3`], `100.0%` coverage — keyed `HashVersionV3` audit default, `pdf`/`storage`/`notifications` hardening, and submodule root pins updated to `v0.28.0`).
    - `Abeta-dev/cloud-native-observability`: `v0.7.2` → **`v0.8.0`** (`9` Grafana dashboards, `7` ArgoCD child apps including fail-closed `observability-network-policies`, `100.0%` `demo-app` coverage).
    - `Abeta-dev/sdui-bff`: `v0.7.2` → **`v0.8.0`** (`199` indexed symbols, 6 binary/checksum assets + multi-arch GHCR — secure defaults: header-identity opt-in, JWT-only tenant isolation, Postgres fail-fast startup & `/readyz` readiness, Abeta Pay / Express order overflow guards, merged `Vary` headers, bounded in-memory caches, and Scalar SRI pinning).
    - `Abeta-dev/react-libs`: `v0.42.0` → **`v0.43.0`** (all `8` scoped `@abeta.dev/*` packages + omnibus = `9` npm packages live on npmjs with Sigstore OIDC provenance & GitHub Packages, `1,692` indexed symbols — consent-by-default `AnalyticsEngine`, OAuth state expiry/error handling, Kanban accessibility, and strict `0.x` peer upper caps `>=0.43.0 <0.44.0`).
    - `Abeta-dev/kmp`: `v0.13.0` → **`v0.14.0`** (`1,498` indexed symbols — paired with `bff@v0.12.0` on `proxy.golang.org`, all 14 KMP multiplatform modules published on GitHub Packages, Apple Release XCFrameworks on GitHub Releases, and `Abeta-dev/kmp-spm@0.14.0` mirror; sensitive form persistence, Android secure store, hosted-root auth, BFF JWT/HMAC, and offline queue hardening. Maven Central `0.14.0` mirrors on Sonatype Central Portal's `2027-01-01` monthly file-count quota reset).
  - Synchronized `v0.6.13`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.13`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.12] - 2026-12-29

### Added
- **Lessons Learned register (`docs/LESSONS_LEARNED.md`)**: 13 lessons from the Dec 24–28, 2026 cross-repo review of go-libs, react-libs, go-app-kit, go-fintech-india, kmp, kmp-spm, sdui-bff and cloud-native-observability, each with what happened, the rule, and the gate that enforces it (safe-by-default behaviour, security fixes that change the default, one implementation per concern, docs in the same PR, no hand-copied counts or versions, guards that read canonical versions instead of hard-coding them, claims backed by tests, coverage is not correctness, interaction tests for lifecycle fixes, fake time instead of wall-clock asserts, retrying cross-repo fetches, publish before documenting a release, statutory rules verified at the source).
- **Cross-repo docs version-drift guard (`harness/check_docs_drift.py`)**: scans each registry repo's `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `llms.txt`, `llms-full.txt`, `docs/llms.txt`, `public/llms*.txt`, `docs/index.html`, `docs/site/index.html`, `.github/copilot-instructions.md`, docs-sync agent/instruction files and AI-DLC workflow pins (tag pins and SHA pins with a `# vX.Y.Z` comment; Go submodule paths such as `kmp/bff@v…` are not compared with the root version), and flags any sibling-repo or hub version that is newer than the registry canonical or more than `--max-minor-lag` (default 2) minor releases behind it. `CHANGELOG.md` is not scanned. Supports `--mode local|remote|auto`, `--override-repo`, and `--warn-only`. First run against live `main` found 19 stale mentions (go-libs, go-fintech-india, cloud-native-observability, react-libs).
- **Control Plane portal card** for the lessons register and drift guard (`docs/site/index.html`), linking to the files on GitHub because the Pages build publishes neither; `tests/test_ide_configs_and_skills.py` now checks that every relative portal link is a file `pages.yml` publishes.
- **Ruthless PR review Pillar 8 — Secure Defaults, Claim Truth & Same-PR Docs** in `skills/abeta-ruthless-pr-review/SKILL.md`, `.github/agents/ruthless-pr-reviewer.agent.md`, and the `harness/ruthless_ai_review.py` system prompt.

### Fixed
- **Transient upstream errors no longer fail cross-repo gates**: `harness/wire_parity_check.py` (and `check_docs_drift.py`, which shares its fetcher) now retries `raw.githubusercontent.com` 5xx, 429 and network errors (including timeouts and disconnects while reading the body) up to 4 attempts with exponential backoff, and raises 404 and other 4xx at once. `503 Backend.max_conn reached` previously failed the wire-parity check on unrelated PRs (go-libs, Dec 25; go-app-kit#103, Dec 28).
- **`harness/ruthless_pr_audit.py` DRY clone detection skips import blocks**: lines inside a Go `import ( ... )` block or a multi-line TypeScript import (`import {`, `import type {`, `import React, {`) are no longer counted as logic, so sibling packages with the same import list no longer fail `ruthless-pr-audit` with `HIGH duplicate-code-block`. Enter/exit rules are per stack (Go closes on `)`, TS on its `from '...'` specifier with or without `;`, `}from` or Prettier `semi: false`), so a malformed import cannot hide real clones later in the file (tests in `tests/test_ruthless_pr_audit.py`).

### Changed
- `ci.yml` reports docs version drift on every run (`--warn-only` until the existing drift in each repo is fixed, then it can block).

- Synchronized `v0.6.12`, federated Context Graph (`7,123` symbols, `213` RAG chunks), `SECURITY.md`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, all 8 AI IDE/CLI configs, `llms.txt` / `docs/llms.txt` / `llms-full.txt`, `scripts/*`, `harness/*`, and `evals/reports/*`.

## [0.6.11] - 2026-12-28

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`7,118` symbols, `213` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org`, GitHub Releases & `Abeta-dev/kmp-spm`):
    - `Abeta-dev/go-libs`: `v0.24.0` → **`v0.25.0`** (and `telemetry/otlp/v0.25.0`; `70` root packages / `57` Depth-0 leaves, `2,030` indexed symbols, `100.0%` coverage — `hmacauth` host & chosen-header canonical signing `SignHTTPRequest`/`SignCanonicalRequest`/`CanonicalHost`/`RequireHostSignature`/`SignedHeaders`/`ErrInvalidSignedHeader`; and `reverseproxy` `Config.DefaultHeaders`, `Config.OnErrorWithRequest`, `Proxy.RouteCircuitState`, and `ErrInvalidHeader`).
    - `Abeta-dev/go-app-kit`: `v0.27.0` → **`v0.28.0`** (and `mongo/v0.28.0`, `storage/s3/v0.28.0`; `20` root packages + `2` submodules, `18` domain skills, `1,269` indexed symbols, `100.0%` coverage — `audit` opt-in `HashVersionV3` keyed HMAC hash chain `WithHashKey`/`VerifyChainV3`/`VerifyChainAcrossEpochsWithKeys`/`ErrMissingHashKey`/`ErrInvalidHashKey`/`ErrUnknownHashKey`; plus root dependency upgrades to `go-libs@v0.24.0`, `go-fintech-india@v0.17.0`, and `pgx/v5@v5.14.0`).
    - `Abeta-dev/sdui-bff`: `v0.7.1` → **`v0.7.2`** (`193` indexed symbols — upgraded `go-libs@v0.24.0`, `go-app-kit@v0.27.0`, `pgx/v5@v5.14.0` and synchronized docs/OpenAPI).
    - `Abeta-dev/layout-engine`: `v0.5.3` → **`v0.5.4`** (`166` indexed symbols — upgraded `go-libs@v0.24.0`, `pgx/v5@v5.14.0` and synchronized docs/OpenAPI).
    - `Abeta-dev/kmp`: `v0.12.0` → **`v0.13.0`** (`1,495` indexed symbols — paired with `bff@v0.11.4` on `proxy.golang.org`, LWW clock-skew clamping `DEFAULT_MAX_CLOCK_SKEW_MS`/`maxClockSkewMs`/`stampOriginDeviceId`, `X-Cache-Epoch` + `KtorHttpTransport` `CacheEpochTracker`/`CacheEpochHeader`, `SecretScrubber` header/Basic/URL credential redaction, and `kotlinx-datetime 0.9.1`. Note: KMP `v0.13.0` GitHub Release, Apple XCFrameworks, `kmp-spm@0.13.0`, and `bff@v0.11.4` are live, while Maven Central `0.13.0` mirrors on Sonatype Central Portal's `2027-01-01` monthly file-count quota reset).
  - Synchronized `v0.6.11`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.11`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.10] - 2026-12-28

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`7,091` symbols, `213` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org`, `registry.npmjs.org` & GitHub Pages):
    - `Abeta-dev/go-libs`: `v0.23.0` → **`v0.24.0`** (and `telemetry/otlp/v0.24.0`; `70` root packages / `57` Depth-0 leaves, `2,022` indexed symbols [`1,946` root + `76` `telemetry/otlp`], `100.0%` coverage — `fileguard` active-content PDF rejection & `WithAllowPDFActiveContent`; `deltasync` server-clock skew clamping & `WithStampOrigin`; `securityheaders` OWASP `X-XSS-Protection: 0` & `WithHSTSPreload`; `oauthstate` oldest-state eviction & `WithRejectWhenFull`; `piimask` `ScrubMap` for `http.Header`/`url.Values` & `HMACClientIP`; `httpclient` idempotent-only retries (`WithIdempotentRetryOnly`) & single-close body contract; `jwks` HTTPS enforcement (`ErrInsecureJWKSURL`), 24h stale cache (`DefaultMaxStaleAge`), & RS256 (`GetRSAPublicKey`); `reverseproxy` response header forwarding & header-timeout SSE; `async` errgroup cancellation; `shutdown` ordered `PhaseIngress`/`PhaseDefault`/`PhaseResources`; `retry` `errors.Join(ctx.Err(), lastErr)`; `tokenmgr` proactive refresh outage fallback; and `sqlite` per-connection `driver.Connector` PRAGMAs & tx-bound context queries).
    - `Abeta-dev/go-fintech-india`: `v0.16.0` → **`v0.17.0`** (`31` domain files, `476` exported AST symbols [`280` CodeGraph top-level entries], `127` golden vectors, `100.0%` coverage — overflow-checked `Money` arithmetic `AddChecked`/`SubChecked`/`MulChecked`/`NewMoneyFromRupeesChecked`/`ErrMoneyOverflow`; decimal-exact `NewMoneyFromFloat` & JSON rupee rounding; strict PAN 4th-character assigned holder-type validation `ErrInvalidPANEntityType`; and per-head half-rate intra-state CGST/SGST rounding matching `gst-by-state-02`).
    - `Abeta-dev/go-app-kit`: `v0.26.0` → **`v0.27.0`** (and `mongo/v0.27.0`, `storage/s3/v0.27.0`; `20` root packages / `15` Depth-0 leaves + `2` submodules, `18` domain skills, `1,254` indexed symbols [`1,000` root + `190` `mongo` + `64` `storage/s3`], `100.0%` coverage — `pdf` SSRF loopback proxy & CSP blocking remote fetches/JS by default (`WithNetworkAccess`/`WithJavaScript`); `expirywatch` per-item `WarnWindow`, `EvaluateByCategory`, `UpcomingWithin`; `avscan` `Result.FailedOpen`; `consent` `HMACIP` & deprecated `HashIP`; `notifications` FCM JWT/request error propagation; `scheduler` & `mongo.LeaseStore` `ServerClockLeaseStore`/`UsesServerClock()`; and submodule root pins updated to `v0.26.0`).
    - `Abeta-dev/react-libs`: `v0.41.0` → **`v0.42.0`** (all `8` scoped `@abeta.dev/*` packages + omnibus = `9` npm packages live on npmjs with Sigstore OIDC provenance, `1,685` indexed symbols, `99` zero-dep native leaves / `132` standalone UI micro-bundles, `0` import cycles, AST `0` unguarded browser `process` refs — `@abeta.dev/ui` `ImageViewer` URL sanitization, `ProofOfWorkCertificate` opt-in `verified` default `false`, `/* @__PURE__ */` tree-shakeable barrel `<40 KB`, `@abeta.dev/core` `formatMinorCurrency` Node 22 ICU fix & pure validator factories, `@abeta.dev/mcp` package-relative knowledge loading, `@abeta.dev/analytics` `loadGtagScript` default `"denied"` GA4 Consent Mode v2, `@abeta.dev/india` per-head half-rate CGST/SGST split & positive-amount/VPA `generateUpiPayUri`, and lockstep `>=0.41.0` internal peer floors).
  - Synchronized `v0.6.10`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.10`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.9] - 2026-12-25

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`7,056` symbols, `213` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org`, `registry.npmjs.org` & GitHub Pages):
    - `Abeta-dev/go-libs`: `v0.22.0` → **`v0.23.0`** (and `telemetry/otlp/v0.23.0`; `70` root packages / `57` Depth-0 leaves, `2,000` indexed symbols [`1,924` root + `76` `telemetry/otlp`], `100.0%` coverage — PRs `#104`–`#108` hardening `ginmw`/`httpmw` tenant-bound RBAC, fail-closed `RequireTenant`, and hardened JWT `AuthMiddleware`; caller+route-scoped `idempotency` with fail-closed `413` body fingerprinting, `Set-Cookie` stripping, and O(1) active-lock-safe `MemoryStore`; per-key `flightStripes` stale-write-safe `cache` invalidation with SWR panic containment and bounded LRU default; URL-escaped path + query `hmacauth` signing with min-heap non-evicting `NonceStore`/`ReplayGuard`; `circuitbreaker` completed-call success preservation & concurrent half-open probe guard; and `ratelimit` default IPv6 `/64` masking & `DefaultMaxKeys` cap).
  - Synchronized `v0.6.9`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.9`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.8] - 2026-12-24

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`7,021` symbols, `213` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org`, `registry.npmjs.org` & GitHub Pages):
    - `Abeta-dev/go-libs`: `v0.21.0` → **`v0.22.0`** (and `telemetry/otlp/v0.22.0`; `70` root packages / `57` Depth-0 leaves, `1,965` indexed symbols [`1,889` root + `76` `telemetry/otlp`], `100.0%` coverage — `cacheepoch` global-only epoch mode & `http.ResponseController` `FlushError()`/`Flush()` support, `fileguard` upload hardening closing UTF-16 signed-`int` slice-bounds overflow, Unicode prolog, tiny-prefix UTF-8 BOM & byte-0 active-HTML smuggling bypasses, and SRP split into `markup.go`/`polyglot.go`/`textprefix.go`).
    - `Abeta-dev/go-app-kit`: `v0.25.0` → **`v0.26.0`** (and `mongo/v0.26.0`, `storage/s3/v0.26.0`; `20` root packages / `15` Depth-0 core engines + `2` submodules, `18` domain skills, `1,246` indexed symbols [`993` root + `189` `mongo` + `64` `storage/s3`], `100.0%` coverage — MongoDB `PushDeviceStore` in `mongo`, opt-in `privacy` pre-audit string-value redaction w/ fail-closed truncated PEM & Slack/webhook scrubbing + budget truncation, FCM HTTP v1 `webpush.notification` & `data.priority` defaults, and submodule root pins updated to `v0.25.0`).
    - `Abeta-dev/react-libs`: `v0.40.0` → **`v0.41.0`** (`9` npm packages with Sigstore OIDC provenance, `1,685` indexed symbols, `3,648` Vitest tests across `359` test files, `114` SSR tests, `0` import cycles, AST-verified `0` unguarded browser `process` refs — GA4 Consent Mode v2 & `FirebaseAnalyticsAdapter` + lazy `addAdapter` consent sync + `sanitizeGa4Params` hardening in `@abeta.dev/analytics`; FCM SW `webpush.notification`/`fcm_options.link` envelope parity with `go-app-kit` + fail-closed `actions`/`defaultClickPath` sanitization in `@abeta.dev/push`; and `@abeta.dev/core` hooks & `dwell-tracker` `pageshow` hardening).
  - Synchronized `v0.6.8`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.8`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.7] - 2026-12-24

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`6,987` symbols, `213` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org`, `registry.npmjs.org` & GitHub Pages):
    - `Abeta-dev/go-app-kit`: `v0.24.0` → **`v0.25.0`** (and `mongo/v0.25.0`, `storage/s3/v0.25.0`; `20` root packages / `15` Depth-0 core engines + `2` submodules, `18` domain skills, `1,230` indexed symbols [`988` root + `178` `mongo` + `64` `storage/s3`], `100.0%` coverage — `outbox.RelayConfig.Now` injectable clock, `notifications.SanitizePushAssetURL` & centralized `PushPayload` SVG/non-asset URL hardening across Web Push/FCM/APNs, and submodule root pins updated to `v0.24.0`).
    - `Abeta-dev/react-libs`: `v0.39.1` → **`v0.40.0`** (`9` npm packages with Sigstore OIDC provenance, `1,674` indexed symbols, `3,635` Vitest tests across `359` test files, `113` SSR tests, `0` import cycles, AST-verified `0` unguarded browser `process` refs — consent-gated `@abeta.dev/analytics` with `defineAnalyticsTaxonomy`/`createTypedTracker`, zero-dep `observeWebVitals`/`createWebVitalsAnalyticsReporter`, scrubbed `createErrorBoundaryReporter`, and W3C `traceparent`/`createObservabilityHeaders`; hardened `@abeta.dev/push` SW/template/FCM asset URL sanitization rejecting SVG/percent-encoded SVG/root HTML URLs & isolated SSE `localStorage` fallback bus; externalized `@abeta.dev/talent` `ProofOfWorkCertificate` (`42.64 KB`) & full Vitest/axe-core suite; cross-bundle LIFO Escape stack, idempotent `toEpochMs`, polymorphic `StandardCard`, `DataSheet` `--sheet-pin`/RTL popover, `PdfViewer` worker isolation, and `docs/recipes/frontend-observability-and-nextjs-architecture.md`).
  - Synchronized `v0.6.7`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.7`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.6] - 2026-12-23

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`6,940` symbols, `212` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org` & GitHub Pages):
    - `Abeta-dev/go-app-kit`: `v0.23.0` → **`v0.24.0`** (and `mongo/v0.24.0`, `storage/s3/v0.24.0`; `20` root packages / `15` Depth-0 core engines + `2` submodules, `18` domain skills, `1,229` indexed symbols [`987` root + `178` `mongo` + `64` `storage/s3`] — `mongo` `AuditFilter` UTC time-range bounds `From`/`To`/`ErrInvalidTimeRange` & safe literal substring search `Query`/`MaxAuditQueryLength`/`ErrInvalidAuditQuery`, `Connect` `WithTimeout`/`WithNilSliceAsEmpty` options, `MetricsMonitor` atomic `PoolClearedTotal` counter, fail-closed nil/uninitialized `*ScopedStore` receiver guards in `storage`, and submodule root pins updated to `v0.23.0`).
  - Synchronized `v0.6.6`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.6`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.5] - 2026-12-23

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`6,935` symbols, `212` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`registry.npmjs.org` & `proxy.golang.org`):
    - `Abeta-dev/react-libs`: `v0.37.0` → **`v0.38.0`** (`9` npm packages with Sigstore provenance, `1,628` indexed symbols, `3,457` Vitest tests, `0` runtime + `0` type-only import cycles — eliminated all `13` remaining `@radix-ui/react-*` packages across `@abeta.dev/ui` and `@abeta.dev/talent` so `0` `@radix-ui/*` peers remain; migrated overlays/menus/select/scroll-area/slider to `1` optional `@base-ui/react` peer via backward-compatible `asChild` + `render` adapter; shipped native zero-dependency live-region `Toast` making `./toast` the `59`th zero-dependency native leaf across `74` standalone UI micro-bundles; extracted internal type-only declarations in `@abeta.dev/core` and `@abeta.dev/analytics` for zero import cycles).
  - Synchronized `v0.6.5`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.5`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.4] - 2026-12-23

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`6,935` symbols, `212` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org` & `registry.npmjs.org`):
    - `Abeta-dev/go-libs`: `v0.20.0` → **`v0.21.0`** (and `telemetry/otlp/v0.21.0`; `70` root packages / `57` Depth-0 leaves, `1,958` indexed symbols [`1,882` root + `76` `telemetry/otlp`] — zero-dependency Depth-0 `phoneutil` ITU-T E.164 normalization, strict validation, country-code splitting & DPDP/GDPR masking with zero-alloc hot paths, plus deterministic `admintoken` tamper-test fix).
    - `Abeta-dev/go-fintech-india`: `v0.15.0` → **`v0.16.0`** (`31` domain files, `471` exported symbols, `127` golden vectors [`110` frozen shared + `17` `tds_aggregates`], `275` CodeGraph-indexed top-level entries — injectable-clock Cashfree webhook verification `ValidateCashfreeWebhookAt`/`VerifyCashfreeWebhookAt`, `0 allocs/op` `FlexPaise` JSON number/string exact paise decoder, and pure-stdlib `PaymentGatewayAdapter`/`GatewayRegistry`/`RazorpayAdapter`/`CashfreeAdapter`).
    - `Abeta-dev/go-app-kit`: `v0.21.0` → **`v0.23.0`** (and `mongo/v0.23.0`, `storage/s3/v0.23.0`; `20` root packages / `15` Depth-0 core engines + `2` submodules, `18` domain skills, `1,224` indexed symbols [`987` root + `173` `mongo` + `64` `storage/s3`] — `notifications` recipient-timezone & per-call quiet-hours `DispatchWithOptions`, NIST P-256 `ValidateWebPushSubscription`/`ValidatePushDevice`, `notifications/pgstore` `PushDeviceStore` & PgBouncer `json.RawMessage` compatibility, `storage` `SupportsPresignPost`, and `mongo` sentinel parity with `go-libs`).
    - `Abeta-dev/react-libs`: `v0.36.0` → **`v0.37.0`** (`9` npm packages with Sigstore provenance, `1,628` indexed symbols, `3,435` Vitest tests — `@abeta.dev/ui` zero-Radix native primitives eliminating 14 core `@radix-ui/react-*` packages down to `13` optional Radix peers across `58` zero-Radix leaves / `74` standalone UI micro-bundles plus `./error-state` leaf & `RangeSlider` `minGap`/`summary`; `@abeta.dev/core` `createSignOutStateWiper` `clearOpenStoresOnBlocked` & `./media` `isCompressibleRasterMime`/`passthroughOnDecodeError`; `@abeta.dev/auth/core` `createSessionHint` source metadata & `crossTabOnly`; `@abeta.dev/push` `preLogoutUnsubscribe`, `bindAuthLogout` `localOnly`, SW window-client receipt/rotation relay, `channelScope`, and `onReconnect` REST delta reconciliation).
  - Synchronized `v0.6.4`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.4`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.3] - 2026-12-22

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`6,819` symbols, `210` RAG chunks, `73` nodes, `81` edges, `60` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org` & `registry.npmjs.org`):
    - `Abeta-dev/go-libs`: `v0.19.0` → **`v0.20.0`** (and `telemetry/otlp/v0.20.0`; `69` root packages / `56` Depth-0 leaves, `1,944` indexed symbols [`1,868` root + `76` `telemetry/otlp`] — `telemetry/otlp` `/v1/logs` batching `LogExporter` & trace-correlated `SlogHandler`, `cache` `GetOrFetchSWR`, `budgetguard`, `admintoken`, `forwardauth`, `obsring`, `cacheepoch`, `oauthstate` `StateStore`/`SealedStore`/`RedactError`/`BuildSafeCallbackRedirect`, `runtimesettings` writable `Registry` & admin HTTP handler, `fileguard` lossless JPEG/PNG `StripImageMetadata`, `httpclient` `BatchThrottleGuard`, `pagination` `TimeIDCursor`, `buildinfo` `HeaderValue`, `configlayer` `PolicyPositiveCap`/`ResolveInt64`).
    - `Abeta-dev/go-fintech-india`: `v0.14.0` → **`v0.15.0`** (`27` domain files, `406` exported symbols, `127` golden vectors [`110` frozen shared + `17` `tds_aggregates`], `221` CodeGraph-indexed top-level entries — zero-allocation `FinancialYear.BoundsUTCIST` half-open UTC interval helper).
    - `Abeta-dev/go-app-kit`: `v0.20.0` → **`v0.21.0`** (and `mongo/v0.21.0`, `storage/s3/v0.21.0`; `19` root packages / `15` core engines + `2` submodules, `18` domain skills incl. `go-app-kit-lgtmclient`, `go-app-kit-upload`, `go-app-kit-privacy`, `1,202` indexed symbols [`965` root + `173` `mongo` + `64` `storage/s3`] — DPDP/GDPR `privacy` `Exporter` & `ErasureOrchestrator`, staged secure `upload` `Pipeline`/`ScanWorker`/`GCWorker`, SSRF-hardened `lgtmclient`, and `mongo` `RuntimeSettingsStore`/`OAuthStateStore`/`CacheEpochStore`).
    - `Abeta-dev/react-libs`: `v0.35.0` → **`v0.36.0`** (`9` npm packages with Sigstore provenance, `1,602` indexed symbols — `@abeta.dev/core` `./media` EXIF-stripping canvas compressor & ThumbHash codec, `createDualTransportClient`, `uploadBlobToSlot`, `parseCacheEpochHeader`/`createLiveCacheInvalidator`, `createApiVersionStore`, `createSignOutStateWiper`, `createScopedHeaderStore`, `parseSafeMarkdown`, template engine, `reconcileTimeline`, `createDwellTracker`, ISO countries, `useSignedUrlCache`/`useLinkPreviewExtractor`/`useDwellReadObserver`/`useReverseScrollAnchor`; `@abeta.dev/ui` `37` zero-Radix leaves / `60` standalone UI micro-bundles adding `CountryPicker`, `PercentageSplitEditor`, `AsyncCombobox`, `DeltaPill`, `Sparkline`, `DeviceFrame`, `MarkdownInline`, `LinkPreviewCard`, `ComposerCommandMenu`, `SectionAnchorBar`; `@abeta.dev/auth/core` `createOAuthStateStore`/`createSessionHint`; `@abeta.dev/analytics/react` `useThrottledRoutePing`).
  - Synchronized `v0.6.3`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.3`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.2] - 2026-12-22

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`5,970` symbols, `201` RAG chunks, `70` nodes, `78` edges, `57` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org` & `registry.npmjs.org`):
    - `Abeta-dev/go-libs`: `v0.18.0` → **`v0.19.0`** (and `telemetry/otlp/v0.19.0`; `64` root packages, `1,610` indexed symbols — `tokenmgr` `Seed`/`ForceRefresh`, `sse` isolated silent-subscriber pools & `PublishToKeys`, `fileguard` OOXML/OLE2/CSV & Unicode ZIP canonicalization, `ratelimit` serverless platform header & `MaxKeysSetter`, `impersonation` `BlockedMethodPathMatcher`, `piimask` contact links & category placeholders, `stringutil` `MaskEmail`/`MaskPhone`, `loopbackguard` path normalization, `telemetry/otlp` cleartext guard).
    - `Abeta-dev/go-fintech-india`: `v0.13.0` → **`v0.14.0`** (`27` domain files, `405` exported symbols, `127` golden vectors [`110` frozen shared + `17` `tds_aggregates`], `220` CodeGraph-indexed top-level entries — Section `194I` monthly aggregate rent withholding `CalculateTDSWithAggregates` & `TDSThresholdInput`).
    - `Abeta-dev/go-app-kit`: `v0.19.0` → **`v0.20.0`** (and `mongo/v0.20.0`, `storage/s3/v0.20.0`; `16` root packages + `2` submodules, `15` domain skills incl. `go-app-kit-mongo` & `go-app-kit-storage-s3`, `964` indexed symbols — `mongo` `RevocationStore`/`AuditStore.ListFiltered`/`LastTail`/`Connect`/`Ping`/`MetricsMonitor`, `storage` & `storage/s3` presigning interfaces + `WithPresignURLRewriter` + R2 detection + `OptionCopier`, `linkpreview` `CachedFetcher`/`WithSkipHosts`/`ExtractFirstURL`, `outbox` `BackoffFunc` & savepoint-safe `pgstore`, `notifications` `ResendSender` headers & Resend inbound webhook parser).
    - `Abeta-dev/cloud-native-observability`: `v0.7.1` → **`v0.7.2`** (`9` Grafana `11.6` dashboards, OTel Collector `0.119.0` `service.telemetry.metrics.readers`, anchored `url.path` tail sampling, K8s `podMonitor`/`serviceMonitor` + `NetworkPolicy`, volume-gated `FrontendAPIFiveXXSurge`, non-root `demo-app` on `alpine:3.23.8`, Loki `3.4.2`, Tempo `2.7.2`).
    - `Abeta-dev/react-libs`: `v0.34.0` → **`v0.35.0`** (`9` npm packages, `1,326` indexed symbols — `@abeta.dev/core` offline retry queue FSM, ephemeral blob registry & pure universal validators, `@abeta.dev/ui` `RangeSlider`, `AppSplashScreen`, `DataSheet` enhancements & `27` zero-Radix leaves / `50` micro-bundles, `@abeta.dev/auth/impersonation-banner` zero-Radix leaf & PKCE `@abeta.dev/auth/core`, `@abeta.dev/push` authenticated SSE streaming with watchdog & cross-tab leader election).
  - Synchronized `v0.6.2`, `SECURITY.md` (`0.6.x` Active / Current `v0.6.2`), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/{check_ecosystem_drift,wire_parity_check,ruthless_ai_review}.py`, and `evals/reports/*`.

## [0.6.1] - 2026-12-22

### Fixed
- **Resilient AI Review HTTP Parsing (`harness/ruthless_ai_review.py`)**: Added explicit `Accept: application/json` + `User-Agent` headers and converted empty, non-JSON (`json.JSONDecodeError`), and timed-out HTTP responses in `http_post_json` into `RuntimeError` so `openai/gpt-4.1` cleanly falls back to `openai/gpt-4.1-mini` (or graceful fallback comment) instead of crashing on transient empty gateway bodies.
- **Exact XML Scalar-Overwrite Rule Precision (`harness/ruthless_security_rules.py`)**: Scoped `go-xml-attr-scalar-overwrite` strictly to XML attribute loops that assign `= <attr>.Value` into a scalar variable without checking `<attr>.Name.Space`, eliminating false positives on immediate-return attribute inspection loops (e.g., `inspectContentTypesXML`).

## [0.6.0] - 2026-12-22

### Added
- **Centralized Brutal Multi-Chunk AI PR Reviewer (`harness/ruthless_ai_review.py` + `tests/test_ruthless_ai_review.py` + upgraded `.github/workflows/reusable-ruthless-ai-review.yml`)**:
  - Replaces 400+ lines of copy-pasted inline YAML scripts across consuming repositories with one zero-dependency, unit-tested, 100% fork-safe Python engine.
  - Filters generated/lockfile noise from LLM token budgets, prioritizes production code → infra/Docker/K8s/alerts → tests → docs, and reviews up to **4 chunks (`~96 KiB`)** before synthesizing one deduplicated verdict (`VERDICT: MERGE-READY` or `VERDICT: NEEDS FIXES` with `**[P0/BLOCKING]**`/`**[P1/HIGH]**` citations and `Reviewed commit: <sha>`).
  - Injects full 6-step grounded context (`abeta-ruthless-pr-review` + stack addon skill, repo `pr-reviewer.agent.md`, `AGENTS.md`, Architecture/Flow/Pattern docs, and domain skills index).
  - Supports BYOK auto-upgrade (`ANTHROPIC_API_KEY` → `claude-sonnet-4-6`, `GEMINI_API_KEY` → `gemini-2.5-pro`, `OPENAI_API_KEY` → `gpt-4.1`) and zero-secret GitHub Models defaulting to `openai/gpt-4.1` with automatic graceful fallback to `openai/gpt-4.1-mini`.
  - Upserts sticky summary comment AND posts a real commit-anchored Pull Request `COMMENT` review (`--post-pr-review`) so `reusable-pr-review-gate.yml` (`check_pr_review_gate.py`) mechanically blocks merge whenever `P0`/`P1` findings remain unaddressed.
- **13 New Real-World Deterministic Security, Concurrency, Reliability & Observability Rules (`harness/ruthless_security_rules.py`, wired into `harness/ruthless_pr_audit.py`)**:
  - **Go**: `go-xml-attr-scalar-overwrite` (`BLOCKING`), `go-mongo-raw-bson-without-validate` (`HIGH`), `go-s3-double-trim-amz-meta` (`HIGH`), `go-netip-isloopback-zone-check` (`MEDIUM`), `go-excessive-positional-primitives` (`MEDIUM`).
  - **React / TypeScript / Push**: `react-no-render-ref-mutation` (`HIGH`), `push-fcm-gettoken-without-subscription-check` (`HIGH`), `ts-parsefloat-validator-trailing-garbage` (`MEDIUM`).
  - **Docker / Kubernetes / OTel**: `dockerfile-require-non-root-user` (`HIGH`), `k8s-netpol-wildcard-internal-ports` (`HIGH`), `otel-deprecated-telemetry-address` (`HIGH`), `otel-tail-sampling-exact-path-match` (`HIGH`).
  - **PR Title Hygiene**: `naming-no-tracking-prefix-pr-title` (`HIGH`, via `--pr-title`).

### Changed
- **Hardened Reusable Workflows (`.github/workflows/reusable-{ruthless-pr-review,ruthless-ai-review,wire-parity,pr-review-gate}.yml`)**:
  - Added optional `harness_ref` input across all 4 reusable workflows so callers can pin both the workflow YAML and checked-out harness scripts to the exact same immutable 40-char commit SHA.
  - Enabled `strict_parity: true` by default in `reusable-wire-parity.yml` (`--strict-parity`), passed `--pr-title` in `reusable-ruthless-pr-review.yml`, and made `reusable-pr-review-gate.yml` safely skip on non-PR `push` events so callers can run all 4 AI-DLC gates in one unified `aidlc-gates.yml` workflow.
- Synchronized `v0.6.0`, `SECURITY.md` (`0.6.x` Active / `0.5.x` Maintenance), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, all 8 AI IDE configs, `llms*.txt`, `graph/*`, and `evals/reports/*`.

## [0.5.0] - 2026-12-21

### Added
- **Centralized Brand Hygiene & Folder/File/Symbol Naming Guardrails (`harness/ruthless_pr_audit.py`, `harness/check_hygiene.sh`, `.github/workflows/reusable-hygiene-gate.yml`)**:
  - Enforces self-explanatory domain/behavior naming across directories, filenames, functions, methods, classes, types, and tests (`HIGH` severity rules `naming-no-tracking-prefix-folder`, `naming-no-tracking-prefix-file`, `naming-no-tracking-prefix-symbol`) while preserving legitimate major API/schema versions and protocol/crypto identifiers.
  - Enforces centralized brand hygiene rejecting non-Abeta legacy and third-party company names across all consuming `Abeta-dev` repositories, with linear-time `O(N)` TypeScript test-title extraction (eliminating regex backtracking).
- **Anti-Rubber-Stamp PR Review Integrity Gate (`harness/check_pr_review_gate.py`, `.github/workflows/reusable-pr-review-gate.yml`, `tests/test_pr_review_gate.py`)**:
  - Deterministically blocks merge (`exit 1`) on unresolved non-outdated review threads, active non-bot `CHANGES_REQUESTED` reviews, or blocking markers on the current `headRefOid` lacking a strictly newer non-blocking confirmation review on the exact same commit SHA.
- **Canonical Wire-Parity Strict Flag (`harness/wire_parity_check.py`)**:
  - Added `--strict-parity` as the canonical strict-verification flag across all 5 frozen cross-repo wire contracts.

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`5,727` symbols, `200` RAG chunks, `68` nodes, `76` edges, `55` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org` & `registry.npmjs.org`):
    - `Abeta-dev/go-libs`: `v0.17.0` → **`v0.18.0`** (and `telemetry/otlp/v0.18.0`; `64` root packages, `1,589` indexed symbols).
    - `Abeta-dev/go-fintech-india`: `v0.12.0` → **`v0.13.0`** (`26` domain files, `403` exported symbols, `110` golden vectors, `218` CodeGraph-indexed top-level entries).
    - `Abeta-dev/go-app-kit`: `v0.18.0` → **`v0.19.0`** (and `mongo/v0.19.0`, `storage/s3/v0.19.0`; `16` root packages + `2` submodules, `854` indexed symbols).
    - `Abeta-dev/cloud-native-observability`: `v0.7.0` → **`v0.7.1`** (`9` Grafana dashboards, hardened PromQL/OTLP/alerts & demo-app).
    - `Abeta-dev/react-libs`: `v0.33.1` → **`v0.34.0`** (`9` npm packages with Sigstore provenance, `1,216` indexed symbols).
  - Synchronized `v0.5.0`, `SECURITY.md` (`0.5.x` Active / Current, `0.4.x` Maintenance), `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 AI IDE/CLI configs, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/check_ecosystem_drift.py`, `harness/wire_parity_check.py`, `evals/reports/*`, and `tests/test_ide_configs_and_skills.py`.

## [0.4.5] - 2026-12-21

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`5,641` symbols, `200` RAG chunks, `55` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org`):
    - `Abeta-dev/layout-engine`: `v0.5.2` → **`v0.5.3`** (upgraded to `go-libs@v0.17.0`, SHA-pinned `codeql-action@v4.39.7`, synced OpenAPI/docs/`llms*.txt`, `166` indexed symbols).
    - `Abeta-dev/sdui-bff`: `v0.7.0` → **`v0.7.1`** (upgraded to `go-libs@v0.17.0` & `go-app-kit@v0.18.0` via `outbox/pgstore` + `PGOutboxStore`, guarded `strconv.ParseFloat` against `NaN`/`±Inf`, split cohesive `pg_store_inbox.go` & `openapi_{paths,schemas}.go`, `193` indexed symbols).
    - `Abeta-dev/kmp` (`v0.12.0` `main` refresh): atomic `codeql-action@v4.39.7` + `github-actions` Dependabot grouping, `Ktor 3.6.3`, `KSP 2.3.16`, `bff` `go-libs@v0.17.0` (`1,491` indexed symbols).
  - Synchronized `v0.4.5` and updated ecosystem versions/metrics across `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SECURITY.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 IDE/agent config headers, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/check_ecosystem_drift.py`, `harness/wire_parity_check.py`, and `evals/reports/*`.

## [0.4.4] - 2026-12-21

### Added
- **Automated Cross-Repo Golden-Vector SHA-256 & ITA 2025 Payment-Code Wire-Parity Enforcement (`contracts/india-tax-kyc-v1.json` v1.1.0 & `harness/wire_parity_check.py`)**:
  - Extended `contracts/india-tax-kyc-v1.json` with all 15 ITA 2025 Section 393(1) ITNS 281N payment-code routes (`194A(BANK_SENIOR)`→`393(1)-1020`, `194A(BANK)`→`393(1)-1021`, `194A(OTHER)`→`393(1)-1022`, `194J(BA)`→`393(1)-1028`, `194R(INKIND)`→`393(1)-1034`, fail-closed ambiguous `194A`/`194I`/`194J`), `packages/india/src/{tds-registry.ts,statutory-vectors.ts}`, and the 3 shared golden-vector fixtures (`golden_gst_fy2025-26.json`, `golden_tds_fy2025-26.json`, `golden_tds_fy2026-27.json` — `110` vectors total).
  - Added `_check_india_payment_codes` and `_check_india_golden_vectors` in `harness/wire_parity_check.py` (with `fetch_repo_bytes`) enforcing exact byte-for-byte SHA-256 identity and vector counts between `go-fintech-india/testdata` and `react-libs/packages/india/src/__tests__/fixtures`, plus unit test `test_wire_parity_detects_golden_vector_sha256_drift` in `tests/test_mcp_and_harness.py`.

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`5,640` symbols, `200` RAG chunks, `55` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org` & `registry.npmjs.org`):
    - `Abeta-dev/go-libs`: `v0.15.0` → **`v0.17.0`** (`64` root packages + `telemetry/otlp` submodule, `1,574` indexed symbols).
    - `Abeta-dev/go-fintech-india`: `v0.11.0` → **`v0.12.0`** (`397` exported symbols across `26` domain files, `110` shared golden vectors, `0 allocs/op` `TDSPaymentCode`).
    - `Abeta-dev/go-app-kit`: `v0.15.1` → **`v0.18.0`** (`16` root packages + `mongo` & `storage/s3` submodules, `HashVersionV2` UUIDv7 audit, `795` indexed symbols).
    - `Abeta-dev/react-libs`: `v0.30.0` → **`v0.33.1`** (`9` npm packages incl. optional Radix/qrcode peers, `@layer components` order, DataSheet adapter/`loadMore`, `110` India golden vectors, WebView helpers & PDF canvas controls, `1,207` indexed symbols).
  - Synchronized `v0.4.4` and updated ecosystem versions/metrics across `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SECURITY.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, `skills/abeta-aidlc-wire-parity/SKILL.md`, all 8 IDE/agent config headers, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/check_ecosystem_drift.py`, `harness/wire_parity_check.py`, and `evals/reports/*`.

## [0.4.3] - 2026-12-18

### Changed
- **Post-Release Federated Context Graph & Ecosystem Registry Sync (`5,445` symbols, `197` RAG chunks, `55` total skills)**:
  - Updated `registry/repos.json`, `graph/ecosystem-context-graph.json`, `graph/rag-chunks.jsonl`, `graph/ecosystem-knowledge-report.md`, `llms.txt`, `docs/llms.txt`, and `llms-full.txt` against live published `main` branches and public registries (`proxy.golang.org` & `registry.npmjs.org`):
    - `Abeta-dev/go-libs`: `v0.12.0` → **`v0.15.0`** (`64` packages, `1,549` indexed symbols).
    - `Abeta-dev/go-fintech-india`: `v0.10.0` → **`v0.11.0`** (`385` exported symbols across `26` domain files, CGST Rule 35 & Section 170 rounding).
    - `Abeta-dev/go-app-kit`: `v0.13.0` → **`v0.15.1`** (`12` core engines + `2` `pgstore` adapters incl. `avscan` & `linkpreview`, `13` domain skills, `685` indexed symbols).
    - `Abeta-dev/react-libs`: `v0.27.0` → **`v0.30.0`** (`9` npm packages incl. `@abeta.dev/core`, `9` domain skills, `1,151` indexed symbols).
  - Synchronized `v0.4.3` and updated ecosystem versions/metrics across `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SECURITY.md`, `docs/*`, `docs/site/index.html`, `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, all 8 IDE/agent config headers, `scripts/install_skills.sh`, `scripts/sync_ecosystem_graph.py`, `harness/check_ecosystem_drift.py`, `harness/wire_parity_check.py`, and `evals/reports/*`.

### Fixed
- **Wave-2 UPI Handle Parity Check (`harness/wire_parity_check.py`)**: Updated `check_india_tax_kyc_parity` to recognize split `UPI_PSP_HANDLE_REGEX = /^[a-zA-Z0-9]` in `react-libs` (`packages/india/src/upi.ts`) alongside `@[a-zA-Z0-9]`, achieving 100% Wave-2 wire parity with zero advisories (`--strict-wave2` clean).

## [0.4.2] - 2026-12-18

### Added
- **3 New Frozen Cross-Repo Wire Contracts (`contracts/`)**:
  - `contracts/india-tax-kyc-v1.json`: Canonical TDS section enums (`194C_IND` through `194R`), CGST Rule 35 GST-first inclusive rounding formula & exact integer-paise golden vectors (`10000@28% -> 7812/2188`, `10010@12% -> 8937/1073`), GSTIN position-13 `[1-9A-Z]`, ITD PAN 4th-char `[ABCFGHLJPT]`, UPI strict decimal + alphanumeric handle `[a-zA-Z0-9]`, and fixed IST (`UTC+05:30`) cutoff rules.
  - `contracts/impersonation-wire-v1.json`: RFC 8693 actor claim wire contract (`session_id`, `tenant_id`, RFC 3339 + epoch ms/sec `expires_at`, fail-closed `read_only` mode, headers `X-Impersonation-Active` / `X-Impersonation-Mode`, error codes `IMPERSONATION_EXPIRED` / `IMPERSONATION_BLOCKED`).
  - `contracts/http-envelope-v1.json`: Standard headers (`X-Request-ID`, `X-Tenant-ID`, `X-App-Version`, `X-Client-App-Version`, `X-Page-Version`, `RateLimit-*`, `Retry-After`) and opaque HTTP 500 error policy (`X-Content-Type-Options: nosniff`, forbidding raw `err.Error()` exposure).
- **Deepened Cross-Repo Wire-Parity Harness (`harness/wire_parity_check.py`) & MCP Support (`mcp/server.py`)**:
  - Added structural, mathematical (CGST Rule 35 golden vectors), and cross-repo parity checks for `india-tax-kyc-v1`, `impersonation-wire-v1`, and `http-envelope-v1`, with `--strict-wave2` mode for upcoming upstream Wave-2 assertions while keeping default CI green against current `main`.
  - Updated `mcp/server.py` (`abeta_check_wire_contract`) to dynamically serve all 5 frozen wire contracts.
- **New Deterministic Ruthless PR Audit Checks (`harness/ruthless_pr_audit.py`)**:
  - Added zero-false-positive static rules `go-parsefloat-nan-inf-guard` (missing `math.IsNaN`/`math.IsInf` guards on numeric/amount/rate `strconv.ParseFloat` calls), `go-clear-dialtls-with-dialtlscontext` (clearing `DialTLSContext = nil` without clearing legacy `DialTLS = nil`), and `ts-eventsource-auth-header` (native browser `EventSource` paired with `Authorization` header helpers), with full unit test coverage in `tests/test_ruthless_pr_audit.py`.
- **Supply-Chain Automation & Skill-Version Guardrail**:
  - Added `.github/dependabot.yml` for weekly `github-actions` updates.
  - Added automated guardrail in `harness/check_hygiene.sh` and `tests/test_ide_configs_and_skills.py` verifying `skills/abeta-ecosystem/SKILL.md` and `skills/abeta-aidlc-push-fullstack/SKILL.md` versions stay locked to `registry/repos.json`, plus workflow SHA-pinning verification across `.github/workflows/*.yml`.

### Fixed
- **Stacked-PR Diff Scoping (`.github/workflows/reusable-ruthless-pr-review.yml`)**: Replaced hardcoded `git fetch ... origin main` with dynamic base-ref resolution honoring explicit `inputs.base_ref` and PR `${{ github.base_ref }}` so stacked PRs fetch and diff their exact base branch safely.
- **GitHub Actions Supply-Chain Pinning**: Pinned all 11 remaining tag references (`actions/setup-python`, `actions/configure-pages`, `actions/upload-pages-artifact`, `actions/deploy-pages`) across `.github/workflows/*.yml` to verified 40-char commit SHAs.
- **Security Policy Continuity (`SECURITY.md`)**: Closed the `0.3.x` version gap (`0.4.x` Active / Current, `0.3.x` Maintenance, `0.2.x` & `0.1.x` End of Life).

### Changed
- Updated `skills/abeta-review-addon-react-ts/SKILL.md` to cover `@abeta.dev/core` and `EventSource` auth-header constraints; synced `skills/abeta-ecosystem/SKILL.md`, `skills/abeta-aidlc-push-fullstack/SKILL.md`, `skills/abeta-aidlc-wire-parity/SKILL.md`, `AGENTS.md`, `README.md`, `docs/*`, `docs/site/index.html`, IDE configs, `llms*.txt`, and federated graph/eval artifacts to `v0.4.2`.

## [0.4.1] - 2026-12-17

### Fixed
- Split `.github/workflows/reusable-ruthless-pr-review.yml` into a strictly read-only (`permissions: contents: read`) automatic PR static audit gate and a dedicated `.github/workflows/reusable-ruthless-ai-review.yml` (`models: read`, `pull-requests: write`, `issues: write`) so read-only callers like `aidlc-gates.yml` satisfy GitHub Actions least-privilege permission inheritance and OpenSSF Scorecard checks.

## [0.4.0] - 2026-12-17

### Added
- **Deterministic Ruthless PR Review Static Harness (`harness/ruthless_pr_audit.py` + `tests/test_ruthless_pr_audit.py`)**:
  - Zero-dependency static auditor enforcing SOLID, Clean Code, DRY (cross-file normalized clone detection), cohesion (`max-file-loc`, `max-function-loc`), minimal footprint, performance (`go-hoist-replacer`, `go-hoist-regexp`, `go-no-stw-readmemstats`, `go-prefer-slices-sortfunc`, `go-uuid-omitzero`, `ts-o1-own-property-lookup`, `react-no-omnibus-import`, `kmp-no-runblocking`, `kmp-rethrow-cancellation`, `promql-clamp-min-divisor`, `promql-serverless-pool-scope`), and local-path/secret hygiene.
- **5 New Portable PR Review & Stack Addon Skills (`11` Hub Skills Total)**:
  - `skills/abeta-ruthless-pr-review/SKILL.md`: Zero-leniency self-PR & external-PR review + auto-remediation closure harness.
  - `skills/abeta-review-addon-go/SKILL.md`: Go 1.26 zero-alloc, leaf-DAG, concurrency & `.golangci.yml` addon.
  - `skills/abeta-review-addon-kotlin-kmp/SKILL.md`: KMP/Compose 4-layer, BCV ABI, coroutine & Detekt addon.
  - `skills/abeta-review-addon-react-ts/SKILL.md`: React 19/TS RSC, SSR, single-source DRY, bundle-budget & ESLint SonarJS addon.
  - `skills/abeta-review-addon-observability/SKILL.md`: PromQL clamp/scope/cardinality, Promtool boundary & OTel addon.
- **Zero-Secret Public-Repo Reusable Workflow & Custom Agent (`.github/workflows/reusable-ruthless-pr-review.yml`, `.github/agents/ruthless-pr-reviewer.agent.md`, `docs/LINTER_STANDARDS.md`)**:
  - Runs deterministic static ruthless audit on every PR and supports fork-safe zero-secret advisory AI reviews on public GitHub repositories via **GitHub Models (`models: read` + `GITHUB_TOKEN`)** using trusted `main` policies and stack addon skills.

### Changed
- Updated `harness/check_hygiene.sh`, `tests/test_ide_configs_and_skills.py`, `registry/repos.json`, `SECURITY.md` (`0.4.x` Active / Current), `AGENTS.md`, `README.md`, `CLAUDE.md`, `GEMINI.md`, `docs/*`, `llms.txt` ↔ `docs/llms.txt`, and federated graph/eval artifacts to `v0.4.0`.

## [0.3.0] - 2026-12-17

### Added
- **Pre-Merge Cross-Repo Wire-Parity Reusable Workflow (`.github/workflows/reusable-wire-parity.yml`)**:
  - Added repeatable `--override-repo <repo_id>=<local_dir>` support with path-containment validation in `harness/wire_parity_check.py`.
  - Enables `go-app-kit`, `sdui-bff`, `react-libs`, and `kmp` PRs to validate unmerged wire-contract changes live against frozen `push-wire-v1` & `sdui-wire-v1` contracts and sibling repos pre-merge.
  - Added self-contained pass + drift-detection unit test (`test_wire_parity_override_repo_pass_and_detect_drift`).
- **Pull-Based Nightly Auto-Sync PR (`.github/workflows/nightly-sync.yml`)**:
  - Added `auto-sync-pr` job (job-scoped `contents: write` + `pull-requests: write`, `persist-credentials: false` + `gh auth setup-git`) that refreshes `graph/`, `llms*.txt`, and `evals/reports/` and opens/updates a PR on `chore/nightly-ecosystem-sync` whenever upstream symbols drift — requiring zero cross-repo PATs.

### Fixed
- Fixed filename-stem regex anchoring in `.github/workflows/reusable-hygiene-gate.yml` so `scripts/check_docs_guardrails.sh` and `scripts/check_brand_hygiene.sh` are properly excluded when called from sibling Abeta repos, and extended `SKILL.md` frontmatter validation to cover both `skills/*/SKILL.md` and `.skills/*/SKILL.md` (`react-libs`).

### Changed
- Synchronized `v0.3.0` across all manifests, docs, IDE instruction headers, scripts, portal HTML, `SECURITY.md` (`0.3.x` Active / Current), `llms.txt` ↔ `docs/llms.txt`, and `llms-full.txt`.

## [0.2.1] - 2026-12-17

### Added
- **Security & Supply-Chain Workflows**:
  - Added `.github/workflows/codeql.yml` (`CodeQL Analysis` for `python` and `actions` with `security-extended` queries, SHA-pinned actions, and `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24: true`).
  - Added `.github/workflows/scorecard.yml` (`OpenSSF Scorecard` weekly & `main` analysis with SARIF artifact + GitHub Code Scanning upload).
- **Portable Release Bundle & Hosted Skills on GitHub Pages**:
  - Updated `.github/workflows/release.yml` to build and attach `abeta-aidlc-skills-${TAG}.tar.gz` (all 6 skills, `install_skills.sh`, `IDE_AND_AI_SETUP.md`, and native configs for all 8 AI IDEs/CLIs) alongside the 4 federated graph/RAG/eval assets.
  - Updated `.github/workflows/pages.yml` to publish `skills/*/SKILL.md`, `IDE_AND_AI_SETUP.md`, and `install_skills.sh` directly to `https://abeta-dev.github.io/abeta-aidlc/`.
- **Workflow Hardening Tests**:
  - Added `test_github_actions_workflows_hardened` in `tests/test_ide_configs_and_skills.py` asserting all 7 workflows declare explicit `permissions:`, `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24: true`, and `persist-credentials: false`.

### Changed
- Upgraded `.github/workflows/ci.yml` and `.github/workflows/nightly-sync.yml` with `bash -n` + `shellcheck`, live federated graph freshness checks (`python3 ./scripts/sync_ecosystem_graph.py --mode remote --check`), SHA-pinned `actions/checkout`, explicit timeouts, and Node 24 action runtime.
- Upgraded `.github/workflows/reusable-hygiene-gate.yml` with optional `check_skills_and_ide_configs` (default `true`) validating `skills/*/SKILL.md` frontmatter, `.codex/config.toml` TOML, and JSON IDE/MCP configs for any consuming Abeta-dev repository.
- Synchronized `v0.2.1` across all docs, IDE instruction files, scripts, portal HTML, `llms.txt` ↔ `docs/llms.txt`, and `llms-full.txt`.

## [0.2.0] - 2026-12-16

### Added
- **5 New Cross-Repo Portable AI-DLC Skills (`skills/*/SKILL.md`, 6 Hub Skills Total)**:
  - `skills/abeta-aidlc-grounding/SKILL.md`: Mandatory 6-step grounding order & anti-hallucination MCP lookup workflow.
  - `skills/abeta-aidlc-wire-parity/SKILL.md`: Contract-first cross-language evolution playbook across Go, TypeScript & Kotlin (`push-wire-v1` & `sdui-wire-v1`).
  - `skills/abeta-aidlc-evals-harness/SKILL.md`: Deterministic Routing, RAG Recall@5/MRR, and Adversarial Guardrail eval authoring & drift auditing.
  - `skills/abeta-aidlc-release-protocol/SKILL.md`: End-to-end PR review, `/impeccable`, docs/CodeGraph/`llms*.txt`, SemVer tag, multi-registry verification & `graphify-out/` protocol.
  - `skills/abeta-aidlc-push-fullstack/SKILL.md`: Full-stack Push Notifications (W3C VAPID, FCM HTTP v1, Direct APNs `.p8`) & SSE Inbox wiring across `go-app-kit@v0.12.0`, `sdui-bff@v0.7.0`, `@abeta.dev/push@0.26.0`, and `kmp :push@0.12.0`.
- **Universal Multi-IDE & Multi-Agent Support (8 AI IDEs/CLIs)**:
  - **OpenAI Codex CLI**: `.codex/config.toml` (native `mcp_servers.abeta_aidlc` stdio config) & `.codex/AGENTS.md`.
  - **Claude Code**: `.mcp.json`, `.claude/settings.json`, and slash commands `/aidlc-check` & `/aidlc-route` (`.claude/commands/`).
  - **Google Gemini CLI & Antigravity**: `.gemini/settings.json`, upgraded `GEMINI.md`, and `.agent/workflows/aidlc-verify.md`.
  - **Cursor**: `.cursor/rules/00-abeta-aidlc-core.mdc` (`alwaysApply: true`) & `.cursor/mcp.json`.
  - **Windsurf**: `.windsurfrules`.
  - **GitHub Copilot & VS Code**: `.vscode/mcp.json`, `.github/instructions/aidlc-guardrails.instructions.md`, and custom agents `@aidlc-architect` & `@aidlc-evaluator` (`.github/agents/`).
  - **JetBrains Junie & OpenCode**: `.junie/guidelines.md` and `opencode.json`.
  - Added portable global skill installer (`scripts/install_skills.sh`), unified setup guide (`docs/IDE_AND_AI_SETUP.md`), and automated JSON/TOML/YAML/frontmatter validation tests (`tests/test_ide_configs_and_skills.py`).

### Changed
- Upgraded `scripts/sync_ecosystem_graph.py` to index all 6 hub AI-DLC skills into `graph/ecosystem-context-graph.json` and `graph/rag-chunks.jsonl`.
- Synchronized `v0.2.0` across `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SECURITY.md`, `docs/*`, `docs/site/index.html`, `llms.txt` ↔ `docs/llms.txt`, and `llms-full.txt`.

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
