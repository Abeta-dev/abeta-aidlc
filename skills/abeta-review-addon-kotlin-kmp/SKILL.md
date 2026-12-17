---
name: abeta-review-addon-kotlin-kmp
description: Kotlin Multiplatform & Compose Multiplatform ruthless PR review addon skill for Abeta-dev/kmp. Enforces Uncle Bob 4-layer boundaries, 1:1 KMP<->Go BFF wire parity, coroutine CancellationException rethrow, Compose performance, BCV ABI stability, WCAG AA/TalkBack, and Detekt complexity/duplication gates.
---

# Kotlin / KMP Ruthless Review Addon (`abeta-review-addon-kotlin-kmp`)

Pair this addon with `skills/abeta-ruthless-pr-review/SKILL.md` for every PR in `Abeta-dev/kmp` (Kotlin `2.5.0`, Compose Multiplatform, Gradle `9.9.4`, Detekt, Go BFF).

## Kotlin / KMP Ruthless Checklist

1. **Uncle Bob 4-Layer Dependency Rule & Footprint**
   - Strictly enforce `Layer 3` (`sdui-layout`, `watch-companion`, `storybook`, `sample-app`) → `Layer 2` (`action-engine`, `network`, `push`) → `Layer 1` (`design-tokens`, `sdui-contracts`, `ui-atoms`) → `Layer 0` (`core`, `state`, `analytics`, `database`).
   - `design-tokens`, `sdui-contracts`, and `ui-atoms` MUST NEVER import `core`, `action-engine`, `network`, or `sdui-layout`.
   - `watch-companion` MUST stay 100% Compose-free; `sdui-layout` MUST stay Room-free by default.
   - Zero hardcoded versions in module `build.gradle.kts` (centralize in `kmp/dependencyManagement/gradle/{libs,internal}.versions.toml`).
2. **1:1 Wire Parity & ABI Stability**
   - Any contract change in `kmp/sdui-contracts`, `kmp/action-engine`, or `kmp/push` MUST match `bff/pkg/sdui/*`, golden JSON fixtures (`bff/testdata/golden/`), and `abeta-aidlc/contracts/{sdui,push}-wire-v1.json`.
   - Verify Binary Compatibility Validator baselines (`./gradlew apiCheck`) across all publishable modules.
3. **Coroutines, Memory & Compose Performance**
   - NEVER swallow `CancellationException` in `catch (e: Exception)` / `catch (e: Throwable)` — rethrow immediately.
   - Zero `runBlocking` or main-thread blocking I/O in production `commonMain`/`androidMain`/`iosMain`/`wasmJsMain`.
   - Mark immutable Compose models `@Immutable`/`@Stable`; `remember` shapes, brushes, formatters, and lambda callbacks to eliminate per-frame recomposition allocations; avoid spread `*array` copies in hot paths.
4. **DRY, Cohesion & Accessibility Craft**
   - Keep production files `<= 600` LOC (`LargeClass`), functions `<= 60` LOC (`LongMethod`), cyclomatic complexity `<= 14`, cognitive complexity `<= 15`, nested depth `<= 4`, and eliminate duplicated string literals/helper logic across targets via `commonMain` expect/actual factoring.
   - Verify WCAG AA contrast across ALL theme presets (Light/Dark), `>= 48.dp` touch targets (`ThemeTokens.sizing.minTouchTarget`), TalkBack/VoiceOver semantics (`Role`, `stateDescription`, `LiveRegionMode.Polite`), reduced-motion support, and interactive Storybook stories for every public `Ui*` atom.
5. **Mandatory Linter & Verification Pointers**
   - Enforce `kmp/detekt.yml` (`CyclomaticComplexMethod`, `CognitiveComplexMethod`, `LongMethod`, `LargeClass`, `NestedBlockDepth`, `TooManyFunctions`, `StringLiteralDuplication`, `SpreadOperator`) + `./scripts/verify_all.sh` (`spotlessCheck`, `detekt`, `apiCheck`, `check`, `allMetadataJar`, `bundleAndroidMainAar`, BFF `-race`, CodeGraph & docs freshness).
