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
while IFS= read -r -d '' f; do
  [ -f "${f}" ] || continue
  case "${f}" in
    .git|.git/*|harness/check_hygiene.sh|harness/ruthless_pr_audit.py|.github/workflows/reusable-hygiene-gate.yml|scripts/sync_ecosystem_graph.py|evals/datasets/guardrail_evals.json|evals/run_evals.py|tests/*|graphify-out/*)
      continue
      ;;
  esac
  m="$(grep -I -nE "${LOCAL_PATH_REGEX}" "${f}" 2>/dev/null || true)"
  if [ -n "${m}" ]; then
    HITS="${HITS}${f}:\n${m}\n"
  fi
done < <(git ls-files -z)

if [ -n "${HITS}" ]; then
  fail "Hardcoded machine-specific path(s) found:\n${HITS}"
else
  echo "   - Local-path-agnostic hygiene: 0 violations"
fi

# 5. Zero private key blocks or raw token patterns
SECRET_RX='(BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|npm_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})'
SHITS=""
while IFS= read -r -d '' f; do
  [ -f "${f}" ] || continue
  case "${f}" in
    .git|.git/*|harness/check_hygiene.sh|harness/ruthless_pr_audit.py|evals/datasets/guardrail_evals.json|tests/*|graphify-out/*)
      continue
      ;;
  esac
  m="$(grep -I -nE "${SECRET_RX}" "${f}" 2>/dev/null || true)"
  if [ -n "${m}" ]; then
    SHITS="${SHITS}${f}:\n${m}\n"
  fi
done < <(git ls-files -z)

if [ -n "${SHITS}" ]; then
  fail "Potential secret material detected:\n${SHITS}"
else
  echo "   - Secret hygiene scan: 0 violations"
fi

# 6. Zero forbidden third-party or legacy brand/company names
FORBIDDEN_BRAND_CI="$(printf '%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s|%s%s' \
  'blin' 'kit' \
  'grof' 'er' \
  'deliv' 'erit' \
  'deliv' 'er-it' \
  'deliv' 'er_it' \
  'pin' 'deal' \
  'influe' 'nceum' \
  'eter' 'nal' \
  'zom' 'ato' \
  'jum' 'bo' \
  'bl_' 'form' \
  'urban' 'house' \
  'urban' 'company' \
  'swig' 'gy' \
  'zep' 'to' \
  'insta' 'mart' \
  'dun' 'zo' \
  'flip' 'kart' \
  'tata cor' 'us' \
  'ada' 'ni' \
  'info' 'sys')"
FORBIDDEN_BRAND_CS="$(printf '(^|[^A-Za-z0-9_])%s%s([^A-Za-z0-9_]|$)' 'U' 'H')"
BHITS=""
while IFS= read -r -d '' f; do
  [ -f "${f}" ] || continue
  case "${f}" in
    .git|.git/*|harness/check_hygiene.sh|.github/workflows/reusable-hygiene-gate.yml|graphify-out/*|go.sum|*/go.sum|package-lock.json|*/package-lock.json|*.png|*.jpg|*.jpeg|*.gif|*.webp|*.ico|*.woff|*.woff2|*.pdf|*.zip|*.jar)
      continue
      ;;
  esac
  m_ci="$(grep -I -nEi "${FORBIDDEN_BRAND_CI}" "${f}" 2>/dev/null || true)"
  if [ -n "${m_ci}" ]; then
    BHITS="${BHITS}${f}:\n${m_ci}\n"
  fi
  m_cs="$(grep -I -nE "${FORBIDDEN_BRAND_CS}" "${f}" 2>/dev/null || true)"
  if [ -n "${m_cs}" ]; then
    BHITS="${BHITS}${f}:\n${m_cs}\n"
  fi
done < <(git ls-files -z)

if [ -n "${BHITS}" ]; then
  fail "Forbidden brand/company name reference(s) detected:\n${BHITS}"
else
  echo "   - Forbidden brand/company hygiene scan: 0 violations"
fi

# 7. Self-explanatory folder and filename naming hygiene (zero tracking/phase/wave/patch-version prefixes)
FOLDER_BAD_RX='(^|[-_])((phase|wave)[-_]?[0-9]+|ab[-_]?hr[-_]?[0-9]+|(gl|rl|ak|up)[-_]?[0-9]{2,}|(jira|eng|lin|pin)[-_]?[0-9]+|v0[0-9]{2,}|v[0-9]+\.[0-9]+(\.[0-9]+)?)($|[-_])'
FILE_BAD_RX='(^|[-_.])((phase|wave)[-_]?[0-9]+|ab[-_]?hr[-_]?[0-9]+|(gl|rl|ak|up)[-_]?[0-9]{2,}|(jira|eng|lin|pin)[-_]?[0-9]+|v0[0-9]{2,}|v[0-9]+\.[0-9]+(\.[0-9]+)?)($|[-_.])'
CAMEL_BAD_RX='(^|[-_.a-z])((Phase|Wave|PHASE|WAVE)[-_]?[0-9]+|(AB|Ab)[-_]?(HR|Hr)[-_]?[0-9]+|(GL|RL|AK|UP|Gl|Rl|Ak|Up)[-_]?[0-9]{2,}|(JIRA|ENG|LIN|PIN|Jira|Eng|Lin|Pin)[-_]?[0-9]+|[Vv]0[0-9]{2,})($|[-_.A-Z])|(^|[-_.])((phase|wave)[-_]?[0-9]+|ab[-_]?hr[-_]?[0-9]+|(gl|rl|ak|up)[-_]?[0-9]{2,}|(jira|eng|lin|pin)[-_]?[0-9]+)($|[-_.A-Z])'
NHITS=""
while IFS= read -r -d '' f; do
  [ -f "${f}" ] || continue
  case "${f}" in
    .git|.git/*|graphify-out/*)
      continue
      ;;
  esac
  dir_part="${f%/*}"
  if [ "${dir_part}" != "${f}" ]; then
    rem="${dir_part}"
    while [ -n "${rem}" ]; do
      case "${rem}" in
        */*)
          seg="${rem%%/*}"
          rem="${rem#*/}"
          ;;
        *)
          seg="${rem}"
          rem=""
          ;;
      esac
      case "${seg}" in
        ""|.*) continue ;;
      esac
      if printf '%s\n' "${seg}" | grep -Eqi "${FOLDER_BAD_RX}" || printf '%s\n' "${seg}" | grep -Eq "${CAMEL_BAD_RX}"; then
        NHITS="${NHITS}${f} (folder segment '${seg}')\n"
      fi
    done
  fi
  fname="${f##*/}"
  case "${fname}" in
    CHANGELOG.md|changelog.md) continue ;;
  esac
  base="$(printf '%s\n' "${fname}" | sed -E 's/\.(test|spec|stories)\.[A-Za-z0-9]+$//; s/\.[A-Za-z0-9]+$//')"
  if printf '%s\n' "${base}" | grep -Eqi "${FILE_BAD_RX}" || printf '%s\n' "${base}" | grep -Eq "${CAMEL_BAD_RX}"; then
    NHITS="${NHITS}${f} (filename '${fname}')\n"
  fi
done < <(git ls-files -z)

if [ -n "${NHITS}" ]; then
  fail "Non-descriptive folder/filename naming violation(s) detected:\n${NHITS}"
else
  echo "   - Folder & filename naming hygiene scan: 0 violations"
fi

# 8. Verify skills/abeta-ecosystem/SKILL.md and skills/abeta-aidlc-push-fullstack/SKILL.md versions match registry/repos.json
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
