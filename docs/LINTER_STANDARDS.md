# Abeta-dev Linter & Static Quality Standards (`LINTER_STANDARDS.md`)

All `Abeta-dev` repositories codify Clean Code, SOLID, DRY (zero code repetition), high cohesion, minimal footprint, and high-performance standards directly into repository linters ("pinters") AND the centralized `harness/ruthless_pr_audit.py` gate.

## 1. Go Repositories (`.golangci.yml` v2)

Applies to `go-libs`, `go-app-kit`, `go-fintech-india`, `sdui-bff`, `layout-engine`:

| Dimension | Enforced Linters / Rules | Standard |
| :--- | :--- | :--- |
| **DRY / Zero Repetition** | `dupl` (`threshold: 150`), `goconst` (`min-len: 3`, `min-occurrences: 3`) | Eliminate copy-pasted logic blocks and repeated magic strings in production code (`_test.go` excluded). |
| **Cohesion & Complexity** | `gocyclo` (`<= 15`), `gocognit` (`<= 25`), `revive` (`indent-error-flow`, `superfluous-else`, `empty-block`) | Keep functions small, flat, and single-responsibility. |
| **Performance & Zero-Alloc** | `gocritic` (`performance`, `diagnostic`, `style`), `prealloc`, `perfsprint`, `harness/ruthless_pr_audit.py` | Hoist `strings.NewReplacer`/`regexp.MustCompile`, pre-size slices/builders, avoid STW `runtime.ReadMemStats`, prefer `slices.SortFunc`. |
| **Correctness & Security** | `govet` (`enable-all`), `staticcheck`, `errorlint`, `nilerr`, `bodyclose`, `noctx`, `gosec`, `unparam`, `unused` | Zero swallowed errors, constant-time crypto, context propagation, `omitzero` on `uuid.UUID`. |
| **Footprint & Coverage** | `./scripts/check_leaf_imports.sh`, `./scripts/check_coverage.sh` (`100.0%`), `./scripts/check_deprecation.sh` (`N + 2`) | Depth-0 pure internal leaves; zero heavy transitive leaks. |

## 2. React 19 / TypeScript Repository (`eslint.config.mjs`)

Applies to `react-libs`:

| Dimension | Enforced Linters / Rules | Standard |
| :--- | :--- | :--- |
| **DRY & Complexity** | `sonarjs/no-identical-functions`, `sonarjs/no-duplicated-branches`, `sonarjs/cognitive-complexity`, `sonarjs/no-nested-conditional`, `harness/ruthless_pr_audit.py` | Zero copy-paste mirrors between `src/*` and `packages/*`; share pure logic from `core/`. |
| **Footprint & Leaf Isolation** | `no-restricted-imports` (bans `@abeta.dev/react-libs` and barrel re-entry in `packages/*`), `npm run check:leaf-imports`, `npm run check:size` | Minimal tree-shakeable bundles; zero optional peer leaks. |
| **Security & A11y** | `eslint-plugin-security`, `eslint-plugin-jsx-a11y`, `design-tokens/no-hardcoded-{colors,fonts}`, `design-tokens/no-unsafe-tokens`, `axe-core` | O(1) `Object.getOwnPropertyDescriptor` lookups, WCAG 2.2 AA, semantic tokens only. |
| **React 19 & SSR** | `react-hooks/rules-of-hooks`, `react-hooks/exhaustive-deps`, `npm run check:directives`, `npm run check:ssr`, `tsc --noEmit`, `attw` | Strict `'use client'` vs RSC purity; zero render-time clock/DOM access. |

## 3. Kotlin Multiplatform & Compose Repository (`kmp/detekt.yml`)

Applies to `kmp`:

| Dimension | Enforced Linters / Rules | Standard |
| :--- | :--- | :--- |
| **DRY & Cohesion** | `CyclomaticComplexMethod` (`<= 14`), `CognitiveComplexMethod` (`<= 15`), `LongMethod` (`<= 60`), `LargeClass` (`<= 600`), `NestedBlockDepth` (`<= 4`), `TooManyFunctions` (`<= 11`), `StringLiteralDuplication` | High-cohesion files and methods across `commonMain` and platform targets. |
| **Performance & Coroutines** | `SpreadOperator`, `harness/ruthless_pr_audit.py` (`kmp-no-runblocking`, `kmp-rethrow-cancellation`), Compose `@Immutable`/`remember` | Zero main-thread blocking, zero swallowed `CancellationException`, zero per-frame allocations. |
| **Architecture & ABI** | Uncle Bob 4-layer dependency checks, BCV `./gradlew apiCheck`, `./gradlew spotlessCheck`, `1:1` Go BFF golden fixtures | Strict unidirectional dependencies and binary compatibility. |

## 4. Observability Repository (`cloud-native-observability`)

| Dimension | Enforced Checks | Standard |
| :--- | :--- | :--- |
| **PromQL Correctness & Scope** | `promtool test rules`, `yamllint`, `kubeconform`, `harness/ruthless_pr_audit.py` (`promql-clamp-min-divisor`, `promql-serverless-pool-scope`) | Zero divide-by-zero risks, accurate `max_conns <= 10` serverless scoping, firing + non-firing boundary tests. |
| **Runbook & Profile Parity** | `./scripts/check_version.sh`, `./scripts/check_docs_guardrails.sh`, `demo-app` 100% stdlib & `100.0%` coverage | Every alert anchored in `docs/RUNBOOKS.md` and mounted in both Compose & Single-Node profiles. |
