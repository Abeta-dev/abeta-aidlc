---
applyTo: "**"
---

# Abeta-dev AI-DLC Scoped Guardrail Instructions (`v0.6.11`)

- Always follow the mandatory 6-step grounding order in `AGENTS.md`.
- Keep `llms.txt` and `docs/llms.txt` byte-for-byte identical.
- Keep `CHANGELOG.md`, `SECURITY.md`, `registry/repos.json`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/ARCHITECTURE.md`, and `docs/site/index.html` version-synced.
- Keep 100% local-path-agnostic hygiene (`0` hardcoded local home/user paths).
- Run `./harness/check_hygiene.sh`, `python3 ./harness/wire_parity_check.py --mode auto`, `python3 ./evals/run_evals.py`, and `python3 -m unittest discover -s tests -v` before concluding any change.
