# Multi-IDE & Multi-Agent AI-DLC Setup Guide (`v0.6.11`)

`Abeta-dev/abeta-aidlc` works out-of-the-box with **8 major AI coding IDEs and CLIs**, sharing the exact same **11 portable Agent Skills**, **mandatory 6-step grounding order**, **federated Context Graph**, and **zero-dependency stdio MCP server (`python3 ./mcp/server.py`)**.

---

## 1. Supported AI IDEs & CLIs Matrix

| AI IDE / CLI | Native Instruction File(s) | Native MCP Config | Slash Commands / Custom Agents / Workflows |
| :--- | :--- | :--- | :--- |
| **OpenAI Codex CLI** | [`AGENTS.md`](../AGENTS.md) · [`.codex/AGENTS.md`](../.codex/AGENTS.md) | [`.codex/config.toml`](../.codex/config.toml) | All 11 `skills/*/SKILL.md` (`./scripts/install_skills.sh codex`) |
| **Claude Code** | [`CLAUDE.md`](../CLAUDE.md) · [`AGENTS.md`](../AGENTS.md) | [`.mcp.json`](../.mcp.json) · [`.claude/settings.json`](../.claude/settings.json) | `/aidlc-check` ([`.claude/commands/aidlc-check.md`](../.claude/commands/aidlc-check.md)), `/aidlc-route` ([`.claude/commands/aidlc-route.md`](../.claude/commands/aidlc-route.md)) |
| **Google Antigravity & Gemini CLI** | [`GEMINI.md`](../GEMINI.md) · [`AGENTS.md`](../AGENTS.md) | [`.gemini/settings.json`](../.gemini/settings.json) · [`.mcp.json`](../.mcp.json) | [`.agent/workflows/aidlc-verify.md`](../.agent/workflows/aidlc-verify.md) + all 11 `skills/*/SKILL.md` |
| **Cursor** | [`.cursor/rules/00-abeta-aidlc-core.mdc`](../.cursor/rules/00-abeta-aidlc-core.mdc) | [`.cursor/mcp.json`](../.cursor/mcp.json) | Always-applied MDC rule + MCP server |
| **Windsurf** | [`.windsurfrules`](../.windsurfrules) | [`.mcp.json`](../.mcp.json) | Cascade workspace rules |
| **GitHub Copilot & VS Code** | [`.github/copilot-instructions.md`](../.github/copilot-instructions.md) · [`.github/instructions/aidlc-guardrails.instructions.md`](../.github/instructions/aidlc-guardrails.instructions.md) | [`.vscode/mcp.json`](../.vscode/mcp.json) | `@aidlc-architect` & `@aidlc-evaluator` ([`.github/agents/`](../.github/agents/)) |
| **JetBrains AI / Junie** | [`.junie/guidelines.md`](../.junie/guidelines.md) | [`.mcp.json`](../.mcp.json) | Project guidelines |
| **OpenCode** | [`opencode.json`](../opencode.json) (`AGENTS.md`, `docs/ARCHITECTURE.md`, `skills/abeta-ecosystem/SKILL.md`) | [`opencode.json`](../opencode.json) (`mcp.abeta-aidlc`) | Native local MCP + instructions |

---

## 2. Installing Portable Skills Globally (One Command)

```bash
# Install all 11 cross-repo AI-DLC skills into your preferred CLI/IDE:
./scripts/install_skills.sh codex        # ~/.codex/skills
./scripts/install_skills.sh claude       # ~/.claude/skills
./scripts/install_skills.sh gemini       # ~/.gemini/skills
./scripts/install_skills.sh antigravity  # ~/.gemini/config/skills
./scripts/install_skills.sh cursor       # ~/.cursor/skills
./scripts/install_skills.sh all          # All 5 directories (pass --copy instead of symlink if preferred)
```

---

## 3. Portable AI-DLC Skills Included (`skills/*/SKILL.md`)

1. **`abeta-ecosystem`** — Master full-stack router across all 8 active `Abeta-dev` repositories.
2. **`abeta-aidlc-grounding`** — Mandatory 6-step grounding order & anti-hallucination verification workflow.
3. **`abeta-aidlc-wire-parity`** — Contract-first cross-language evolution (`push-wire-v1`, `sdui-wire-v1`, `india-tax-kyc-v1`, `impersonation-wire-v1`, `http-envelope-v1`) across Go, TypeScript & Kotlin.
4. **`abeta-aidlc-evals-harness`** — Authoring and running deterministic Routing, RAG Recall@5/MRR, and Adversarial Guardrail evals + drift checks.
5. **`abeta-aidlc-release-protocol`** — End-to-end PR review, `/impeccable`, docs/CodeGraph/`llms*.txt`, SemVer tag, multi-registry verification & `graphify-out/` protocol.
6. **`abeta-aidlc-push-fullstack`** — End-to-end Multi-Platform Push Notifications (W3C VAPID, FCM HTTP v1, Direct APNs `.p8`) & SSE Notification Inbox integration across `go-app-kit`, `sdui-bff`, `@abeta.dev/push`, and `kmp :push`.
7. **`abeta-ruthless-pr-review`** — Zero-leniency self-PR & external-PR review + auto-remediation closure harness (`harness/ruthless_pr_audit.py` + `harness/check_pr_review_gate.py`).
8. **`abeta-review-addon-go`** — Go 1.26 zero-alloc, leaf-DAG, concurrency & `.golangci.yml` review addon.
9. **`abeta-review-addon-kotlin-kmp`** — KMP/Compose 4-layer, BCV ABI, coroutine & Detekt review addon.
10. **`abeta-review-addon-react-ts`** — React 19/TS RSC, SSR, single-source DRY, bundle-budget & ESLint SonarJS review addon.
11. **`abeta-review-addon-observability`** — PromQL clamp/scope/cardinality, Promtool boundary & OTel review addon.
