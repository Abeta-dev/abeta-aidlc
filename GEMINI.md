# GEMINI.md — `Abeta-dev/abeta-aidlc` (`v0.6.13`)

This repository is the central **Abeta-dev AI-DLC Control Plane** (`v0.6.13`) federating all 8 active `Abeta-dev` repositories (`go-libs`, `go-fintech-india`, `go-app-kit`, `cloud-native-observability`, `sdui-bff`, `layout-engine`, `react-libs`, `kmp`), with native Gemini CLI / Antigravity MCP config (`.gemini/settings.json`), workflow (`.agent/workflows/aidlc-verify.md`), and 11 portable cross-repo skills (`skills/*/SKILL.md`).

Before writing or reviewing any `Abeta-dev` PR, read [`docs/LESSONS_LEARNED.md`](docs/LESSONS_LEARNED.md) (enforced by Pillar 8 of the ruthless PR review skill), and run `python3 ./harness/check_docs_drift.py --mode auto` to catch stale sibling versions in docs.

Follow [`AGENTS.md`](AGENTS.md) and the mandatory 6-step grounding order before generating code or updating cross-repo contracts, and keep `llms.txt` ↔ `docs/llms.txt`, `graph/*`, `evals/reports/*`, `docs/site/index.html`, IDE configs, and `CHANGELOG.md` synchronized with zero hardcoded local paths.
