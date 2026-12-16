---
description: "Run all Abeta-dev AI-DLC truth gates (hygiene, wire-parity harness, evals, MCP & IDE config tests)."
---

Execute every verification gate in `Abeta-dev/abeta-aidlc` and report exact measured metrics:
1. `./harness/check_hygiene.sh`
2. `python3 ./scripts/sync_ecosystem_graph.py --mode auto --check`
3. `python3 ./harness/wire_parity_check.py --mode auto`
4. `python3 ./evals/run_evals.py`
5. `python3 -m unittest discover -s tests -v`

Never claim pass unless every command exits `0`.
