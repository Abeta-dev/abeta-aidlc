# JetBrains Junie Guidelines — `Abeta-dev/abeta-aidlc` (`v0.6.12`)

1. Follow the mandatory 6-step grounding order defined in [`AGENTS.md`](../AGENTS.md).
2. Use the 11 portable cross-repo skills under `skills/*/SKILL.md` and canonical contracts under `contracts/*.json`.
3. Never hand-edit generated files in `graph/`; always regenerate with `python3 ./scripts/sync_ecosystem_graph.py --mode auto`.
4. Verify every change before completion:
   ```bash
   ./harness/check_hygiene.sh
   python3 ./harness/wire_parity_check.py --mode auto
   python3 ./evals/run_evals.py
   python3 -m unittest discover -s tests -v
   ```
