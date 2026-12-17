# Cross-Repo Patterns & Guardrail Standards — `Abeta-dev/abeta-aidlc` (`v0.4.0`)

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
