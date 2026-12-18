---
name: abeta-review-addon-react-ts
description: React 19 & TypeScript ruthless PR review addon skill for Abeta-dev/react-libs. Enforces RSC/'use client' purity, SSR hydration safety, DRY single-source re-exports, O(1) lookups, bundle budgets, attw ESM/CJS types, WCAG 2.2 AA & /impeccable, and ESLint SonarJS/security rules.
---

# React 19 / TypeScript Ruthless Review Addon (`abeta-review-addon-react-ts`)

Pair this addon with `skills/abeta-ruthless-pr-review/SKILL.md` for every PR in `Abeta-dev/react-libs` (`@abeta.dev/{core,ui,india,talent,auth,analytics,push,mcp}`).

## React / TypeScript Ruthless Checklist

1. **DRY Single-Source-of-Truth & Minimal Footprint**
   - NEVER copy-paste multi-hundred-line modules between `packages/*` and legacy `src/*` — legacy `src/*` shims MUST re-export from `packages/*` (`export * from '../../packages/...'`).
   - Share core parsing/time/math/HTTP/CSV/sanitization utilities via `@abeta.dev/core` (`.` / `./utils` zero-Radix RSC-safe runtime core, `./hooks` SSR-hydration-safe React hooks) and domain `core/` modules (e.g., `getImpersonationRemainingMs`, `toEpochMs`) rather than duplicating logic inside sibling packages or React UI components.
   - Enforce `npm run check:leaf-imports` (zero omnibus `@abeta.dev/react-libs` imports inside `packages/*`, zero barrel re-entries, zero heavy optional peer leaks into leaf bundles) and `npm run check:size` bundle budgets.
2. **RSC, `'use client'` & SSR Hydration Safety**
   - Pure/universal subpaths (`@abeta.dev/core`, `@abeta.dev/core/utils`, `@abeta.dev/india`, `@abeta.dev/auth/core`, `@abeta.dev/analytics`, `@abeta.dev/ui/utils`) MUST contain zero `'use client'`, zero React imports, and zero unguarded browser globals.
   - Client components MUST NOT call `Date.now()`, `new Date()`, `Math.random()`, `window`, or `localStorage` during initial render — defer dynamic client clock/timer state into `useEffect` (with 32-bit `<= 2_147_483_647` ms `setTimeout` overflow guard and cleanup!).
   - Verify `npm run check:directives` and `src/__tests__/ssr-smoke.test.tsx`.
3. **Performance, Numeric Edge Cases & Type Rigor**
   - Replace `O(N)` `Object.entries` key scans with `O(1)` prototype-safe `Object.getOwnPropertyDescriptor(obj, key)` (immune to prototype pollution and `security/detect-object-injection`).
   - Check compact/currency formatters for rounding tier rollover (`999.999` → `1 K`, `99_999.99` → `1 L`, `9_999_999` → `1 Cr`), negative-zero suppression (`-0.001` → `₹0`), and large-integer scientific notation (`>= 1e21`).
   - Ensure hook defaults (`fallback?: boolean`) delegate to provider-level config rather than shadowing it with a hardcoded default.
   - Never pair native browser `new EventSource(...)` with `Authorization` header helpers (native `EventSource` silently ignores custom headers — use HttpOnly cookie `withCredentials: true` or `fetch()` + `ReadableStream`).
   - Respect `exactOptionalPropertyTypes: true`, forbid `any`, use `React.ComponentRef`, and enforce zero-suppression `attw` ESM/CJS types.
4. **WCAG 2.2 AA Accessibility & `/impeccable` Design Craft**
   - `React.useId()` pairings, `>= 44px` interactive targets, `role="status"` + `aria-live="polite"` on dynamic status/expiry badges, `aria-busy="true"` + `motion-reduce:animate-none` spinners, semantic design tokens only (zero raw hex/rgb/hsl).
   - Verify `axe-core` zero violations in Vitest and `0` `/impeccable` findings on web surfaces.
5. **Mandatory Linter & Truth-Gate Pointers**
   - `npm run lint` (`eslint . --max-warnings 0` with `sonarjs`, `security`, `jsx-a11y`, `react-hooks/exhaustive-deps`, `design-tokens/*`, `no-restricted-imports`), `npm run check:types`, `npm run build:packages`, `npm run build`, `npm run check:truth`, `npm run check:ai-artifacts`.
