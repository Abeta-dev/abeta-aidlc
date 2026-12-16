---
name: abeta-aidlc-release-protocol
description: "Execute the mandatory Abeta-dev End-to-End PR Review, /impeccable UI audit, Docs/CodeGraph/llms.txt lock-step sync, SemVer tagging, multi-registry publication verification (Go Proxy, npm OIDC, Maven Central, SwiftPM kmp-spm, GitHub Pages), GitHub About sync, and path-agnostic graphify-out knowledge graph rebuild across any Abeta-dev repository."
---

# Abeta-dev Mandatory End-to-End PR, `/impeccable` & Release Protocol

Use this skill whenever reviewing, updating, merging, or releasing a pull request in any `Abeta-dev` repository:

## 1. Pre-Merge Code, Security & UI Truth Gates
- **Go repos (`go-libs`, `go-fintech-india`, `go-app-kit`, `sdui-bff`, `layout-engine`)**:
  - `gofmt`, `go vet`, `go test -count=1 -race`, `golangci-lint run ./...`, `100.0%` coverage (`check_coverage.sh` where enforced), `check_leaf_imports.sh`, `check_deprecation.sh` (`N+2`), `check_secrets.sh` / TruffleHog / `gitleaks`, `module_agent_review.sh`.
- **React (`react-libs`)**:
  - `npm run lint` (`0` errors), `check:truth` (Checks A–I), `check:types-packages` (`attw` zero `--ignore-rules`), `check:leaf-imports`, `verify:packed-consumers`, Storybook + `axe-core`, `/impeccable detect = []`.
- **KMP (`kmp`)**:
  - `./scripts/verify_all.sh` (brand/path hygiene, owners/CodeGraph/docs/Storybook freshness, `spotlessCheck detekt apiCheck check allMetadataJar bundleAndroidMainAar`, headless sample app, Go BFF `-race`), `:push:macosArm64Test`, `/impeccable detect = []`, `gitleaks` clean across full branch history.
- **Hub (`abeta-aidlc`)**:
  - `./harness/check_hygiene.sh`, `sync_ecosystem_graph.py --check`, `wire_parity_check.py`, `evals/run_evals.py`, `unittest`, `/impeccable detect docs/site/index.html = []`.

## 2. Docs, `llms*.txt`, Skills & Version Lock-Step
- Keep `CHANGELOG.md`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SECURITY.md`, `llms.txt` ↔ `docs/llms.txt`, `llms-full.txt`, `docs/CODEGRAPH.md` / `symbols.json`, `docs/site/index.html` / `docs/index.html`, and `skills/*/SKILL.md` synchronized on the PR itself.
- Keep 100% local-path-agnostic hygiene (`0` hardcoded home/user paths).

## 3. Merge, Annotated Tag, Live Publication & Ecosystem Sync
1. Merge ONLY after 100% green CI + Code Owner approval; delete remote/local head branch and fast-forward `main`.
2. Push annotated SemVer tag `vX.Y.Z` and verify:
   - GitHub Release marked **Latest** with changelog-synced release notes & assets.
   - Live public registries (`proxy.golang.org`, `registry.npmjs.org` with Sigstore provenance, `repo1.maven.org`, `Abeta-dev/kmp-spm`) and GitHub Pages return HTTP `200`.
3. Update GitHub repository "About" counts if packages/modules/atoms changed.
4. Rebuild local gitignored `graphify-out/` from relative `Path(".")` (`0` path leaks) and update `Abeta-dev/abeta-aidlc/registry/repos.json` + federated graph.
