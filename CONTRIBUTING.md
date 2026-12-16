# Contributing to `Abeta-dev/abeta-aidlc`

1. **Follow the Mandatory 6-Step Grounding Order** defined in [`AGENTS.md`](AGENTS.md).
2. **Never hand-edit generated graph files**: update `registry/repos.json` or `contracts/*.json` and re-run `python3 ./scripts/sync_ecosystem_graph.py --mode auto`.
3. **Keep 100% local-path-agnostic hygiene**: zero machine-specific user/home filesystem paths.
4. **Run every local truth gate before opening a PR**:
   ```bash
   ./harness/check_hygiene.sh
   python3 ./scripts/sync_ecosystem_graph.py --mode auto --check
   python3 ./harness/wire_parity_check.py --mode auto
   python3 ./evals/run_evals.py --write-report
   python3 -m unittest discover -s tests -v
   ```
