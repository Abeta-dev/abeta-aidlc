# Abeta-dev Federated Ecosystem Knowledge Report (`v0.6.12`)

Deterministic, 100% local-path-agnostic cross-repository Context Graph & Knowledge Graph spanning all **8 active `Abeta-dev` open-source repositories**.

## 1. Ecosystem Graph Summary

| Metric | Measured Value |
| :--- | ---: |
| **Active Repositories Federated** | `8` |
| **Indexed Exported Symbols (`file:line`)** | `7123` |
| **Portable Agent Skills (`SKILL.md`)** | `60` |
| **Canonical Cross-Repo Wire Contracts** | `5` |
| **Cross-Repo Architectural Bridges** | `6` |
| **Embedding-Ready RAG Chunks** | `213` |

## 2. Repository Matrix & Symbol Coverage

| Repository | Version | Stack / Layer | Symbols | Packages | Skills | Portal / Docs |
| :--- | :---: | :--- | ---: | ---: | ---: | :--- |
| [`Abeta-dev/go-libs`](https://github.com/Abeta-dev/go-libs) | **`v0.25.0`** | `go` (`foundation-go`) | `2030` | `70` | `5` | https://abeta-dev.github.io/go-libs/ |
| [`Abeta-dev/go-fintech-india`](https://github.com/Abeta-dev/go-fintech-india) | **`v0.17.0`** | `go` (`domain-go`) | `283` | `1` | `4` | https://abeta-dev.github.io/go-fintech-india/ |
| [`Abeta-dev/go-app-kit`](https://github.com/Abeta-dev/go-app-kit) | **`v0.28.0`** | `go` (`application-go`) | `1267` | `22` | `18` | https://abeta-dev.github.io/go-app-kit/ |
| [`Abeta-dev/cloud-native-observability`](https://github.com/Abeta-dev/cloud-native-observability) | **`v0.7.2`** | `observability` (`observability-infra`) | `0` | `0` | `4` | https://abeta-dev.github.io/cloud-native-observability/ |
| [`Abeta-dev/sdui-bff`](https://github.com/Abeta-dev/sdui-bff) | **`v0.7.2`** | `go` (`runtime-bff`) | `193` | `14` | `1` | https://github.com/Abeta-dev/sdui-bff |
| [`Abeta-dev/layout-engine`](https://github.com/Abeta-dev/layout-engine) | **`v0.5.4`** | `go` (`sdui-cms`) | `166` | `9` | `1` | https://github.com/Abeta-dev/layout-engine |
| [`Abeta-dev/react-libs`](https://github.com/Abeta-dev/react-libs) | **`v0.42.0`** | `typescript-react` (`web-frontend`) | `1689` | `36` | `9` | https://abeta-dev.github.io/react-libs/ |
| [`Abeta-dev/kmp`](https://github.com/Abeta-dev/kmp) | **`v0.13.0`** | `kotlin-kmp` (`native-multiplatform`) | `1495` | `29` | `7` | https://abeta-dev.github.io/kmp/ |

## 3. Cross-Repo Architectural & Wire-Contract Bridges

| From | To | Contract | Kind | Seam Description |
| :--- | :--- | :--- | :--- | :--- |
| `go-app-kit` | `go-libs` | `urlguard + workerpool + fieldcrypto` | `go_module_dependency` | go-app-kit builds anti-SSRF push validation, bounded async notification fan-out, and encryption atop zero-business-logic go-libs primitives. |
| `sdui-bff` | `go-app-kit` | `push-wire-v1 + outbox + consent` | `go_module_dependency` | sdui-bff wires go-app-kit/notifications (WebPush/FCM/APNs), go-app-kit/consent receipts, and go-app-kit/outbox relay. |
| `react-libs` | `sdui-bff` | `push-wire-v1` | `http_sse_wire_contract` | @abeta.dev/push consumes /api/v1/push/*, /api/v1/notifications/*, and /api/v1/notifications/stream SSE with identical JSON contracts. |
| `kmp` | `sdui-bff` | `push-wire-v1 + sdui-wire-v1` | `http_sse_wire_contract` | kmp :push and :sdui-layout consume identical /api/v1/push/*, /api/v1/notifications/*, and SDUI v1 contracts. |
| `sdui-bff` | `layout-engine` | `sdui-wire-v1` | `http_hydration_contract` | sdui-bff optionally hydrates SDUI screens from layout-engine with zero-dependency standalone fallback. |
| `sdui-bff` | `cloud-native-observability` | `otlp-lgtm-v1` | `telemetry_contract` | Go services export OTLP traces/metrics/logs to cloud-native-observability LGTM stack with RE2 edge PII redaction. |
