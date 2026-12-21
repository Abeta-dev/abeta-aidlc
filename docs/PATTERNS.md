# Cross-Repo Patterns & Guardrail Standards — `Abeta-dev/abeta-aidlc` (`v0.4.5`)

1. **Contract-First Cross-Language Evolution**: Freeze JSON wire contracts in `contracts/*.json` before editing Go, TypeScript, or Kotlin implementations; enforce parity mechanically in `harness/wire_parity_check.py`.
2. **Leaf-Import Isolation Everywhere**:
   - Go: zero cross-sibling imports in `go-libs`, `go-fintech-india`, `go-app-kit` (`check_leaf_imports.sh`).
   - React: zero barrel `@abeta.dev/ui` imports inside sibling packages (`@abeta.dev/ui/<leaf>` only; `firebase` isolated strictly in `@abeta.dev/push/fcm`).
   - KMP: strict layered DAG (`:push` depends only on `:core` + `:network` — zero Compose, zero direct Ktor).
3. **Security-by-Default Wire Guards**:
   - Anti-SSRF endpoint validation (`go-libs/urlguard`) on every browser-supplied push endpoint.
   - AAD-bound AES-256-GCM field encryption (`go-libs/fieldcrypto`) + HMAC-SHA256 `BlindIndex` on stored push secrets.
   - Open-redirect blocking (`clickPath` must start with `/` and reject `//`, `\`, and control chars).
   - Shared-device logout revocation (`DELETE /api/v1/push/devices/{deviceId}` + `UNIQUE(tenant_id, device_id)` ownership rebinding).
4. **Adversarial Guardrail Evals**: Every guardrail rule MUST have both positive (must block) and negative (must allow) test vectors in `evals/datasets/guardrail_evals.json` achieving `100.0%` precision and recall.
5. **Mandatory Folder, File & Symbol Naming Standard**:
   - **Folders & Directories**: Name directories after cohesive domain packages or major API versions (`v1/`, `v2/`). Never embed ticket, audit, phase, wave, or patch-version prefixes (`phase19/`, `wave6/`, `gl-01/`, `rl-01/`, `ab-hr-06/`, `up-11/`, `jira-123/`, `v029/`).
   - **Files**: Name source and test files after the capability they implement or verify (e.g., `core-utils.test.ts`, `push_handler.go`). Never use release/phase/wave/issue prefixes (`server_phase19.go`, `v029-core-utils.test.ts`, `data-sheet-v031.test.tsx`, `gl01_fix.go`, `wave6_builder.kt`). Standard contract/migration/ADR files (`push-wire-v1.json`, `001_*.sql`, `0001-*.md`, `CHANGELOG.md`) are exempt.
   - **Methods, Functions, Classes, Types & Tests**: Use clear, self-explanatory behavior names (`TestCanonicalSnippetsEndToEndResolutionAndValidation`, `expressCommercePrimitivesPopulateFreshAndStoreHome`). Reject ticket/audit/phase/wave/patch tokens (`TestVerify_GL04_*`, `TestRecorder_AK02_*`, `Phase20Server`, `wave6*`, `V030`, `V040`, `V060`, `AB_HR_04`, `RL01`, `UP11`, `JIRA123`) while preserving legitimate protocol/crypto/major-version identifiers (`SHA256`, `P256DH`, `ES256`, `HS256`, `RS256`, `H2C`, `B2B`, `S3`, `HashVersionV2`, `HTTP2`).
   - **Brand Hygiene**: Zero non-Abeta legacy or third-party competitor company names anywhere in tracked source, tests, docs, scripts, or workflows (enforced centrally across all consuming repos by `.github/workflows/reusable-hygiene-gate.yml` and `harness/check_hygiene.sh`).
