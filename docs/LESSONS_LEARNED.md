# Lessons Learned — Abeta-dev Ecosystem Review (Dec 2026)

This register records the mistakes found by the cross-repo review of Dec 24–28, 2026 (go-libs, react-libs, go-app-kit, go-fintech-india, kmp, kmp-spm, sdui-bff and cloud-native-observability), so agents and maintainers do not repeat them. Each lesson states the rule and where it is enforced. Read it with [`skills/abeta-ruthless-pr-review/SKILL.md`](../skills/abeta-ruthless-pr-review/SKILL.md) (Pillar 8) before writing or reviewing a PR.

| # | Lesson | What happened | Rule | Enforced by |
| --- | --- | --- | --- | --- |
| 1 | Defaults are the real API | go-libs bound tenants from a header with no verifier, scoped idempotency keys globally, accepted unsigned hosts; react-libs tracked analytics before consent; sdui-bff trusted `X-User-ID` with auth off; go-app-kit rendered PDFs with network and JavaScript on | Security-relevant behaviour must be safe with zero configuration. The unsafe mode is an explicit, named opt-in (`AllowLegacySignatures`, `consentRequired: false`, `WithUnverifiedTenantHeader`) | Ruthless review Pillar 8; reviewers reject "opt-in hardening" for security fixes |
| 2 | A fix that only adds an option is not a fix | Several Dec 24 findings were "fixed" by adding a safe option while the default stayed unsafe (hmacauth host signing, deltasync origin stamping, keyed audit chain) | A security fix PR states the default before and after. If the default does not change, the PR says why and records the follow-up | Ruthless review Pillar 8; PR body Before/After |
| 3 | One implementation per concern | Three idempotency middlewares, four HMAC token formats, two field ciphers and forked talent/ui components meant fixes reached one copy only | Before adding a second implementation, extend or wrap the first. Copies must delegate to one core | Ruthless review Pillar 3 (DRY) |
| 4 | Docs change in the same PR as the code | cloud-native-observability still advertised go-libs v0.10.0 (canonical v0.25.0); react-libs and go-libs llms files named go-app-kit v0.9.3 / v0.11.0; sdui-bff documented 6 of about 24 environment variables | Every PR that changes behaviour, defaults, counts, versions or configuration updates README, llms.txt, AGENTS.md and agent instructions in the same PR | `harness/check_docs_drift.py` (sibling versions); repo docs guardrails; Pillar 8 |
| 5 | Never hand-copy counts and versions | kmp said "34 atoms" (37 in code) in 7 files and "13 artifacts" (14) in about 15 files; its freshness check passed because the right number also appeared somewhere in each file | Generate counts and versions from code into one source (registry, CodeGraph, generated include) and fail CI on any other value in docs | Repo guardrails must check for wrong values, not only for the presence of the right one; `harness/check_docs_drift.py` for cross-repo versions |
| 6 | A docs guard must not encode the drift | cloud-native-observability's docs-sync agent and instructions hard-coded the stale sibling versions as canonical, so its own guard enforced them | Guards read canonical versions from `registry/repos.json` or live tags, never from a hard-coded list | `harness/check_docs_drift.py` scans `.github/agents/*` and `.github/instructions/*` too |
| 7 | Claims need a test or they get removed | "panic-isolated" cache, "tree-shakeable" barrel, "~2.5 KB" button, "a11y covers all widgets", "Stable, API frozen" labels at v0.x, "DPDP data portability", "Verified On-Chain" label, "14 artifacts on Maven Central" before the release reached Central | Every README claim about safety, size, coverage, compliance or availability links to the test, gate or source that proves it; otherwise reword it | Ruthless review Pillar 7 and 8 |
| 8 | Coverage is not correctness | Many proved bugs sat in packages at 100% statement coverage; react-libs coverage mostly measured re-export shims | Add behaviour tests for multi-user, multi-tenant, multi-replica and failure paths; check what the coverage include list actually measures | Ruthless review Pillar 7 |
| 9 | Fixes can add regressions | The go-libs SSE timeout fix (#110) let an SSE stream hold the circuit breaker's half-open probe slot, so other requests got 503 until it closed (fixed in #128) | When a fix changes timing or lifecycle (timeouts, streaming, cancellation), test its interaction with neighbouring middleware (breakers, rate limits, idempotency) | Ruthless review Pillar 1 |
| 10 | Wall-clock assertions make CI flaky | piimask, cache and circuitbreaker tests asserted real-time budgets and failed under `-race` or CPU load | Use the injectable `clock` or fake time; never assert elapsed wall time in unit tests | Go review addon |
| 11 | Cross-repo gates must survive transient upstream errors | wire-parity failed unrelated PRs on `503 Backend.max_conn reached` from raw.githubusercontent.com | Harness fetches retry 5xx, 429 and network errors with backoff and fail only on real answers | `harness/wire_parity_check.py` `_fetch_with_retry` (also used by `check_docs_drift.py`) |
| 12 | Publish before you document a release | kmp README pointed at 0.13.0 coordinates that Maven Central did not serve yet | Bump install snippets only after the registry serves the version | `harness/check_ecosystem_drift.py` |
| 13 | Verify statutory and legal rules at the source | go-fintech-india missed TDS sections (194T and others) and the ESIC low-wage exemption; go-app-kit called portability a DPDP right | Statutory figures cite the official source and date; unverified rules are marked so | Ruthless review Pillar 6; fintech golden vectors |

## How to use this register

- **Writing a PR:** check lessons 1, 2, 4 and 7 against your diff. If you change a default, a count, a version or a claim, update every doc that mentions it in the same PR.
- **Reviewing a PR:** apply Pillar 8 of the ruthless review skill. A security fix that only adds an option, or a behaviour change without doc updates, is `[HIGH]`.
- **Adding a lesson:** append a row with what happened (repo and PR), the rule, and the gate that enforces it. A lesson with no enforcement names the follow-up that will add one.

## Run the docs drift guard

```bash
# Report drifted sibling-version mentions across all repos (exit 1 on drift)
python3 ./harness/check_docs_drift.py --mode remote

# Report only (CI uses this until existing drift is fixed in each repo)
python3 ./harness/check_docs_drift.py --mode remote --warn-only

# Check a local checkout before pushing
python3 ./harness/check_docs_drift.py --mode local --override-repo go-libs=../go-libs
```

A mention is drift when it names a sibling repo (or this hub) with a version newer than the registry canonical, or more than `--max-minor-lag` (default 2) minor releases behind it. `CHANGELOG.md` is not scanned.
