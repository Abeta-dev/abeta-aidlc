# Codex CLI Guide — `Abeta-dev/abeta-aidlc` (`v0.6.13`)

Codex automatically reads root [`AGENTS.md`](../AGENTS.md) and loads `.codex/config.toml` (wiring the `abeta_aidlc` stdio MCP server).

## Recommended Codex Workflow
1. Ground every task via MCP tools: `abeta_route_task` → `abeta_check_wire_contract` → `abeta_lookup_symbol` / `abeta_search_rag`.
2. Load the matching portable skill from `skills/*/SKILL.md` (`abeta-ecosystem`, `abeta-aidlc-grounding`, `abeta-aidlc-wire-parity`, `abeta-aidlc-evals-harness`, `abeta-aidlc-release-protocol`, `abeta-aidlc-push-fullstack`).
3. Before finishing any change, run all verification truth gates:
   ```bash
   ./harness/check_hygiene.sh
   python3 ./harness/wire_parity_check.py --mode auto
   python3 ./evals/run_evals.py
   python3 -m unittest discover -s tests -v
   ```
