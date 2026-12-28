# GitHub Copilot Instructions — `Abeta-dev/abeta-aidlc` (`v0.6.10`)

Follow `AGENTS.md` and the mandatory 6-step grounding order.
- Never hardcode machine-specific user/home filesystem paths.
- Keep `llms.txt` and `docs/llms.txt` byte-for-byte identical.
- After modifying `registry/repos.json` or `contracts/*.json`, run `python3 ./scripts/sync_ecosystem_graph.py --mode auto`, `python3 ./harness/wire_parity_check.py --mode auto`, `python3 ./evals/run_evals.py --write-report`, `./harness/check_hygiene.sh`, and `python3 -m unittest discover -s tests -v`.
