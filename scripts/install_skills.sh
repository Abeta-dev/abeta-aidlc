#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Portable Skill Installer for Abeta-dev/abeta-aidlc (v0.6.11)
# Installs all 11 cross-repo AI-DLC skills into Codex, Claude Code, Gemini CLI,
# Antigravity, or Cursor user skill directories (symlink or copy).
# Strictly Bash 3.2 compatible.
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
SKILLS_SRC="${ROOT_DIR}/skills"

TARGET="${1:-}"
MODE="${2:---symlink}"

usage() {
  cat <<'EOF'
Usage: ./scripts/install_skills.sh <codex|claude|gemini|antigravity|cursor|all> [--symlink|--copy]

Installs all Abeta-dev AI-DLC portable skills from ./skills/*/SKILL.md into the
selected AI IDE / CLI global skills directory.
EOF
}

if [ -z "${TARGET}" ] || [ "${TARGET}" = "-h" ] || [ "${TARGET}" = "--help" ]; then
  usage
  exit 0
fi

case "${MODE}" in
  --symlink|--copy) ;;
  *)
    echo "Unknown mode: ${MODE} (expected --symlink or --copy)" >&2
    usage
    exit 1
    ;;
esac

install_into() {
  local dest_root="$1"
  mkdir -p "${dest_root}"
  for skill_dir in "${SKILLS_SRC}"/*; do
    [ -d "${skill_dir}" ] || continue
    [ -f "${skill_dir}/SKILL.md" ] || continue
    local name
    name="$(basename "${skill_dir}")"
    local target_path="${dest_root}/${name}"
    rm -rf "${target_path}"
    if [ "${MODE}" = "--copy" ]; then
      cp -R "${skill_dir}" "${target_path}"
    else
      ln -sfn "${skill_dir}" "${target_path}"
    fi
    echo "  installed ${name} -> ${target_path}"
  done
}

case "${TARGET}" in
  codex)       install_into "${HOME}/.codex/skills" ;;
  claude)      install_into "${HOME}/.claude/skills" ;;
  gemini)      install_into "${HOME}/.gemini/skills" ;;
  antigravity) install_into "${HOME}/.gemini/config/skills" ;;
  cursor)      install_into "${HOME}/.cursor/skills" ;;
  all)
    install_into "${HOME}/.codex/skills"
    install_into "${HOME}/.claude/skills"
    install_into "${HOME}/.gemini/skills"
    install_into "${HOME}/.gemini/config/skills"
    install_into "${HOME}/.cursor/skills"
    ;;
  *)
    echo "Unknown target: ${TARGET}" >&2
    usage
    exit 1
    ;;
esac

echo "Done."
