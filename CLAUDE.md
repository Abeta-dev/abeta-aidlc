# CLAUDE.md — `Abeta-dev/abeta-aidlc` (`v0.6.11`)

Read [`AGENTS.md`](AGENTS.md) and [`docs/IDE_AND_AI_SETUP.md`](docs/IDE_AND_AI_SETUP.md) first, and follow the mandatory 6-step grounding order:
`AGENTS.md` → `docs/ARCHITECTURE.md` → `docs/FLOWS.md` → `skills/*/SKILL.md` (11 portable AI-DLC skills) → `graph/ecosystem-context-graph.json` + `llms.txt` / `abeta-aidlc` MCP (`.mcp.json`) → targeted source reads only for verification.

Before writing or reviewing any `Abeta-dev` PR, read [`docs/LESSONS_LEARNED.md`](docs/LESSONS_LEARNED.md) (enforced by Pillar 8 of the ruthless PR review skill).

Claude Code slash commands included in `.claude/commands/`:
- `/aidlc-check` — Run all hygiene, wire-parity, eval & MCP verification gates.
- `/aidlc-route <task>` — Route a cross-stack task via `abeta_route_task` & verified symbols.

Before committing or opening a PR, run all local verification truth gates:
```bash
./harness/check_hygiene.sh
python3 ./harness/wire_parity_check.py --mode auto
python3 ./harness/check_docs_drift.py --mode auto --warn-only
python3 ./evals/run_evals.py
python3 -m unittest discover -s tests -v
```
