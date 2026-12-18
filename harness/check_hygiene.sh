#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Abeta-dev AI-DLC Control Plane — Hygiene, Parity & Local-Path Guardrail Gate
# Strictly Bash 3.2 compatible.
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${ROOT_DIR}"

FAILED=0
fail() {
  echo "FAIL [abeta-aidlc-hygiene]: $*" >&2
  FAILED=1
}

echo "==> Checking Abeta-dev/abeta-aidlc hygiene, parity & version lock-step..."

# 1. Extract canonical release version from CHANGELOG.md
SEMVER_RX='[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z-]+(\.[0-9A-Za-z-]+)*)?'
EXPECTED_VER="$(sed -n -E "s/^## \[(${SEMVER_RX})\].*/\1/p" CHANGELOG.md | head -n1)"
if [ -z "${EXPECTED_VER}" ]; then
  fail "Could not extract canonical version from CHANGELOG.md"
  exit 1
fi
echo "   - Canonical version: v${EXPECTED_VER}"

# 2. Byte-for-byte llms.txt <-> docs/llms.txt parity
if [ ! -s "llms.txt" ] || [ ! -s "docs/llms.txt" ]; then
  fail "llms.txt and docs/llms.txt must both exist and be non-empty"
elif ! cmp -s "llms.txt" "docs/llms.txt"; then
  fail "llms.txt and docs/llms.txt differ"
else
  echo "   - llms.txt <-> docs/llms.txt parity: identical"
fi

# 3. Version parity across canonical entrypoints
for doc in README.md AGENTS.md CLAUDE.md GEMINI.md SECURITY.md llms.txt docs/llms.txt docs/ARCHITECTURE.md docs/site/index.html registry/repos.json; do
  if [ ! -s "${doc}" ]; then
    fail "Missing required canonical document: ${doc}"
  elif ! grep -Fq "${EXPECTED_VER}" "${doc}"; then
    fail "${doc} does not reference canonical version ${EXPECTED_VER}"
  fi
done
echo "   - Version lock-step (v${EXPECTED_VER}): verified"

# 4. Zero hardcoded machine-specific local paths across tracked/repo files
LOCAL_PATH_REGEX='(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|C:[\\/]Users[\\/]|~/Documents|~/Downloads)'
HITS=""
while IFS= read -r f; do
  [ -f "${f}" ] || continue
  case "${f}" in
    .git|.git/*|harness/check_hygiene.sh|harness/ruthless_pr_audit.py|.github/workflows/reusable-hygiene-gate.yml|scripts/sync_ecosystem_graph.py|evals/datasets/guardrail_evals.json|evals/run_evals.py|tests/*|graphify-out/*)
      continue
      ;;
  esac
  m="$(grep -nE "${LOCAL_PATH_REGEX}" "${f}" 2>/dev/null || true)"
  if [ -n "${m}" ]; then
    HITS="${HITS}${f}:\n${m}\n"
  fi
done < <(find . -maxdepth 4 -type f -not -name '.git' -not -path './.git/*' -not -path './graphify-out/*' -not -path '*/__pycache__/*' -not -name '*.pyc' | sed 's|^\./||' | sort)

if [ -n "${HITS}" ]; then
  fail "Hardcoded machine-specific path(s) found:\n${HITS}"
else
  echo "   - Local-path-agnostic hygiene: 0 violations"
fi

# 5. Zero private key blocks or raw token patterns
SECRET_RX='(BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|npm_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})'
SHITS=""
while IFS= read -r f; do
  [ -f "${f}" ] || continue
  case "${f}" in
    .git|.git/*|harness/check_hygiene.sh|harness/ruthless_pr_audit.py|evals/datasets/guardrail_evals.json|tests/*|graphify-out/*)
      continue
      ;;
  esac
  m="$(grep -nE "${SECRET_RX}" "${f}" 2>/dev/null || true)"
  if [ -n "${m}" ]; then
    SHITS="${SHITS}${f}:\n${m}\n"
  fi
done < <(find . -maxdepth 4 -type f -not -name '.git' -not -path './.git/*' -not -path './graphify-out/*' -not -path '*/__pycache__/*' -not -name '*.pyc' | sed 's|^\./||' | sort)

if [ -n "${SHITS}" ]; then
  fail "Potential secret material detected:\n${SHITS}"
else
  echo "   - Secret hygiene scan: 0 violations"
fi

# 6. Verify skills/abeta-ecosystem/SKILL.md and skills/abeta-aidlc-push-fullstack/SKILL.md versions match registry/repos.json
if ! python3 - <<'PY'
import json
import re
import sys
from pathlib import Path

reg = json.loads(Path("registry/repos.json").read_text(encoding="utf-8"))
eco_text = Path("skills/abeta-ecosystem/SKILL.md").read_text(encoding="utf-8")
push_text = Path("skills/abeta-aidlc-push-fullstack/SKILL.md").read_text(encoding="utf-8")

errors = []
for repo in reg["repositories"]:
    rid = repo["id"]
    ver = repo["version"]
    if f"{rid} {ver}" not in eco_text:
        errors.append(f"skills/abeta-ecosystem/SKILL.md frontmatter missing '{rid} {ver}'")
    row_pattern = re.compile(rf"\|[^\n]*{re.escape(rid)}[^\n]*\|\s*`{re.escape(ver)}`\s*\|")
    if not row_pattern.search(eco_text):
        errors.append(f"skills/abeta-ecosystem/SKILL.md routing table missing row for '{rid}' with version '{ver}'")

by_id = {r["id"]: r["version"] for r in reg["repositories"]}
push_expected = {
    "go-app-kit": ("go-app-kit@", True),
    "sdui-bff": ("sdui-bff@", True),
    "react-libs": ("@abeta.dev/push@", False),
    "kmp": ("kmp :push@", False),
}
for rid, (prefix, keep_v) in push_expected.items():
    v = by_id[rid] if keep_v else by_id[rid].lstrip("v")
    if f"{prefix}{v}" not in push_text:
        errors.append(f"skills/abeta-aidlc-push-fullstack/SKILL.md missing '{prefix}{v}'")

if errors:
    for e in errors:
        print(f"  - {e}", file=sys.stderr)
    sys.exit(1)
PY
then
  fail "Skill versions drifted from registry/repos.json"
else
  echo "   - Skill <-> registry/repos.json version lock-step: verified"
fi

if [ "${FAILED}" -ne 0 ]; then
  exit 1
fi
echo "PASS: All Abeta-dev/abeta-aidlc hygiene & lock-step gates passed!"
