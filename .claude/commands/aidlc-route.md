---
description: "Route a cross-stack engineering task across all 8 Abeta-dev repositories using the 6-step grounding order."
---

Given the user's task `$ARGUMENTS`:
1. Call MCP tool `abeta_route_task` (or read `AGENTS.md` + `skills/abeta-ecosystem/SKILL.md`) to identify the exact target repositories and skills.
2. Call `abeta_check_wire_contract` if the task spans Go, React, or KMP.
3. Call `abeta_lookup_symbol` / `abeta_search_rag` to pinpoint exact `file:line` targets before opening any source file.
4. Present a concise cross-repo implementation plan citing verified symbols only.
