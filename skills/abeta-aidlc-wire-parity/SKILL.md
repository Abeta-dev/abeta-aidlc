---
name: abeta-aidlc-wire-parity
description: "Design, evolve, and mechanically verify cross-language wire contracts across Go (go-app-kit, sdui-bff, layout-engine), TypeScript/React (@abeta.dev/push, react-libs), and Kotlin Multiplatform (kmp :push, :sdui-contracts). Use when adding transports, notification categories, SDUI snippets, ActionTypes, or REST/SSE endpoints so zero cross-repo drift enters production."
---

# Abeta-dev Cross-Repo Wire-Parity & Contract-First Skill

Always evolve cross-platform features **Contract-First (Phase 0) → Backend (Phase 1) → Web/PWA (Phase 2) → Native KMP (Phase 3)**.

## 1. Frozen Canonical Contracts
- **Push & Notification Inbox (`contracts/push-wire-v1.json`)**:
  - 5 Transports: `web_vapid`, `fcm_web`, `fcm_android`, `fcm_ios`, `apns_ios`
  - 6 Platforms: `web_desktop`, `web_android`, `web_ios_pwa`, `android`, `ios`, `desktop`
  - Strict `4,096`-byte payload ceiling (`MaxPushPayloadBytes`), zero lock-screen PII, SSRF-safe `urlguard` endpoints, relative `clickPath` (`/…`), and logout revocation (`DELETE /api/v1/push/devices/{deviceId}`).
  - Verified across `go-app-kit/notifications/push_types.go`, `sdui-bff/internal/domain/push.go`, `react-libs/packages/push/src/types.ts`, and `kmp/kmp/push/src/commonMain/kotlin/dev/abeta/kmp/push/PushContracts.kt`.
- **SDUI v1 (`contracts/sdui-wire-v1.json`)**:
  - 23 `SnippetTypes`, 18 `ActionTypes`, 37 Compose UI atoms, 12 publishable KMP modules, string-only `TrackingContract.properties` (`Map<String, String>`), deterministic `snippets.EnsureComponentIDs`.
- **India Tax & KYC v1 (`contracts/india-tax-kyc-v1.json`)**:
  - 10 canonical TDS sections (`194C_IND`–`194R`), 15 ITA 2025 Section 393(1) ITNS 281N payment-code routes (`194A(BANK_SENIOR)`→`1020`, `194A(BANK)`→`1021`, `194A(OTHER)`→`1022`, `194J(BA)`→`1028`, `194R(INKIND)`→`1034`, fail-closed ambiguous `194A`/`194I`/`194J`), byte-for-byte SHA-256 identical shared golden-vector fixtures (`110` vectors across `golden_gst_fy2025-26.json`, `golden_tds_fy2025-26.json`, `golden_tds_fy2026-27.json` between `go-fintech-india/testdata` and `react-libs/packages/india/src/__tests__/fixtures`), CGST Rule 35 GST-first inclusive rounding (`10000@28% -> 7812/2188`, `10010@12% -> 8937/1073`), GSTIN pos-13 `[1-9A-Z]`, ITD PAN 4th-char `[ABCFGHLJPT]`, UPI strict decimal + alphanumeric handle `[a-zA-Z0-9]`, and fixed IST (`UTC+05:30`) cutoffs.
- **Impersonation v1 (`contracts/impersonation-wire-v1.json`)**:
  - RFC 8693 actor claim wire parity (`session_id`, `tenant_id`, RFC 3339 + epoch ms/sec `expires_at`, fail-closed `read_only` default, headers `X-Impersonation-Active` / `X-Impersonation-Mode`, error codes `IMPERSONATION_EXPIRED` / `IMPERSONATION_BLOCKED`).
- **HTTP Envelope v1 (`contracts/http-envelope-v1.json`)**:
  - Standard headers (`X-Request-ID`, `X-Tenant-ID`, `X-App-Version`, `X-Client-App-Version`, `X-Page-Version`, `RateLimit-*`, `Retry-After`) and opaque HTTP 500 error policy (`X-Content-Type-Options: nosniff`, never leaking raw `err.Error()`).

## 2. Evolution Checklist
1. Propose and freeze the JSON schema update in `contracts/<contract>.json` first.
2. Update the Go library/BFF implementation (`go-app-kit` / `sdui-bff`) with `-race` and unit/E2E parity tests.
3. Update TypeScript (`react-libs`) and Kotlin (`kmp`) DTOs and contract tests in lock-step.
4. Run the mechanical wire-parity harness before opening any PR:
   ```bash
   python3 ./harness/wire_parity_check.py --mode auto
   ```
5. Refresh `graph/ecosystem-context-graph.json` via `python3 ./scripts/sync_ecosystem_graph.py --mode auto`.
