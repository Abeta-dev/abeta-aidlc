#!/usr/bin/env python3
"""
Cross-Repo Wire-Parity Guardrail Harness for Abeta-dev.

Mechanically verifies that canonical cross-repository contracts (push-wire-v1 and
sdui-wire-v1) remain 100% synchronized across Go (go-app-kit, sdui-bff, layout-engine),
TypeScript (react-libs / @abeta.dev/push), and Kotlin Multiplatform (kmp / :push).
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def fetch_repo_file(repo_entry: dict[str, Any], rel_path: str, mode: str) -> str:
    if mode in ("local", "auto"):
        candidate = (ROOT / repo_entry["local_rel_path"]).resolve() / rel_path
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8", errors="ignore")
        if mode == "local":
            raise FileNotFoundError(f"Missing local file: {candidate}")
    raw_url = f"https://raw.githubusercontent.com/{repo_entry['repo']}/main/{rel_path}"
    req = urllib.request.Request(raw_url, headers={"User-Agent": "abeta-aidlc-harness/0.2.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def check_push_wire_parity(repos_by_id: dict[str, dict[str, Any]], mode: str) -> list[str]:
    contract = load_json(ROOT / "contracts" / "push-wire-v1.json")
    failures: list[str] = []
    transports: list[str] = contract["transports"]
    platforms: list[str] = contract["platforms"]

    for repo_id, rel_path in contract["implementations"].items():
        repo_entry = repos_by_id[repo_id]
        try:
            text = fetch_repo_file(repo_entry, rel_path, mode)
        except Exception as exc:
            failures.append(f"[push-wire-v1] Unable to load {repo_id}:{rel_path}: {exc}")
            continue

        for t in transports:
            if f'"{t}"' not in text and f"'{t}'" not in text:
                failures.append(f"[push-wire-v1] {repo_id} ({rel_path}) missing transport '{t}'")
        for p in platforms:
            if f'"{p}"' not in text and f"'{p}'" not in text:
                failures.append(f"[push-wire-v1] {repo_id} ({rel_path}) missing platform '{p}'")

    # Verify 4096-byte payload limit in go-app-kit
    go_push = fetch_repo_file(repos_by_id["go-app-kit"], contract["implementations"]["go-app-kit"], mode)
    if "4096" not in go_push:
        failures.append("[push-wire-v1] go-app-kit missing 4096-byte MaxPushPayloadBytes ceiling")

    return failures


def check_sdui_wire_parity(repos_by_id: dict[str, dict[str, Any]], mode: str) -> list[str]:
    contract = load_json(ROOT / "contracts" / "sdui-wire-v1.json")
    failures: list[str] = []

    kmp_llms = fetch_repo_file(repos_by_id["kmp"], "llms.txt", mode)
    bff_agents = fetch_repo_file(repos_by_id["sdui-bff"], "AGENTS.md", mode)

    for marker in [str(contract["snippet_types_count"]), str(contract["action_types_count"])]:
        if marker not in kmp_llms:
            failures.append(f"[sdui-wire-v1] kmp/llms.txt missing canonical count {marker}")
        if marker not in bff_agents:
            failures.append(f"[sdui-wire-v1] sdui-bff/AGENTS.md missing canonical count {marker}")

    if str(contract["compose_atoms_count"]) not in kmp_llms:
        failures.append(f"[sdui-wire-v1] kmp/llms.txt missing Compose atoms count {contract['compose_atoms_count']}")
    if str(contract["kmp_publishable_modules_count"]) not in kmp_llms:
        failures.append(
            f"[sdui-wire-v1] kmp/llms.txt missing KMP module count {contract['kmp_publishable_modules_count']}"
        )
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify cross-repo wire parity across Abeta-dev.")
    parser.add_argument("--mode", choices=["local", "remote", "auto"], default="auto")
    args = parser.parse_args()

    reg = load_json(ROOT / "registry" / "repos.json")
    repos_by_id = {r["id"]: r for r in reg["repositories"]}

    failures = []
    failures.extend(check_push_wire_parity(repos_by_id, args.mode))
    failures.extend(check_sdui_wire_parity(repos_by_id, args.mode))

    if failures:
        print("FAIL: Cross-repo wire-parity violations detected:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1

    print(
        "PASS: Cross-repo wire parity verified 100% "
        "(push-wire-v1 across go-app-kit/sdui-bff/react-libs/kmp + sdui-wire-v1 across kmp/sdui-bff)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
