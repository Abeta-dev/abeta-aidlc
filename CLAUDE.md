# CLAUDE.md — `Abeta-dev/abeta-aidlc` (`v0.1.0`)

Read [`AGENTS.md`](AGENTS.md) first and follow the mandatory 6-step grounding order:
`AGENTS.md` → `docs/ARCHITECTURE.md` → `docs/FLOWS.md` → `skills/abeta-ecosystem/SKILL.md` → `graph/ecosystem-context-graph.json` + `llms.txt` → targeted source reads only for verification.

Before committing or opening a PR, run all local verification truth gates:
```bash
./harness/check_hygiene.sh
python3 ./harness/wire_parity_check.py --mode auto
python3 ./evals/run_evals.py
python3 -m unittest discover -s tests -v
```
