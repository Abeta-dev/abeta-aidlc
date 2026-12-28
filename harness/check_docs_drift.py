#!/usr/bin/env python3
"""
Cross-Repo Documentation Version-Drift Guard for Abeta-dev.

Every Abeta-dev repository describes its siblings in README.md, llms.txt,
AGENTS.md, docs portals and agent instructions. Those mentions are hand-copied,
so they drift: the Dec 2026 ecosystem review found cloud-native-observability
still advertising go-libs v0.10.0 (canonical v0.25.0), and its docs-sync agent
files hard-coding those stale versions as canonical, so the repo's own docs
guard enforced the drift.

This guard reads each repository's documentation and agent-instruction files
and flags any mention of a sibling repository (or of this hub) whose version is
newer than the registry canonical, or more than --max-minor-lag minor releases
behind it within the same major line. Mentions inside CHANGELOG.md are ignored,
because a changelog legitimately records history.

Exit status: 0 when no drift is found (or --warn-only), 1 on drift, 2 on usage
errors. A file that does not exist in a repository (404 or missing locally) is
skipped; any other fetch failure, after the shared retry, stops the run.
"""

from __future__ import annotations

import argparse
import functools
import json
import re
import sys
import urllib.error
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "harness"))

from wire_parity_check import fetch_repo_file, parse_overrides  # noqa: E402

# Files that describe the ecosystem to people and agents. CHANGELOG.md is
# deliberately absent: it records past versions on purpose.
DOC_FILES: tuple[str, ...] = (
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "llms.txt",
    "docs/llms.txt",
    "docs/index.html",
    "docs/site/index.html",
    "llms-full.txt",
    "public/llms.txt",
    "public/llms-full.txt",
    ".github/copilot-instructions.md",
    ".github/agents/docs-sync.agent.md",
    ".github/instructions/docs.instructions.md",
    ".github/workflows/aidlc-gates.yml",
    ".github/workflows/ai-pr-review.yml",
)

SEMVER = r"v?(\d+)\.(\d+)\.(\d+)"
HUB_ID = "abeta-aidlc"


@dataclass(frozen=True)
class Drift:
    repo: str
    path: str
    line: int
    sibling: str
    mentioned: str
    canonical: str
    reason: str

    def render(self) -> str:
        return (
            f"[docs-drift] {self.repo}:{self.path}:{self.line}: {self.sibling} "
            f"{self.mentioned} ({self.reason}; canonical {self.canonical})"
        )


def parse_semver(raw: str) -> tuple[int, int, int] | None:
    m = re.fullmatch(SEMVER, raw.strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


@functools.lru_cache(maxsize=64)
def sibling_pattern(sibling_id: str) -> re.Pattern[str]:
    """Match a sibling name followed closely by a version.

    Accepted forms include `go-libs@v0.25.0`, `go-libs` v0.25.0,
    go-libs v0.25.0, go-libs: v0.25.0, go-libs (`v0.25.0`), Markdown table
    cells such as | [`go-libs`](https://...) | **`v0.25.0`** |,
    abeta-aidlc/.github/workflows/x.yml@v0.6.11, and SHA-pinned reusable
    workflows such as abeta-aidlc/.github/workflows/x.yml@<40-hex sha> # v0.6.1.
    The name must not be part of a longer identifier (so `go-libs` never matches
    inside `my-go-libs-fork`), and only a /.github/workflows/ path may follow it,
    so an independently versioned Go submodule such as kmp/bff@v0.11.4 is not
    compared with the kmp root version.
    """
    name = re.escape(sibling_id)
    space = r"[^\S\r\n]*"
    closers = r"[`'\"*\]]*"
    openers = r"[`'\"*(]*"
    return re.compile(
        rf"(?<![A-Za-z0-9_.-]){name}(?![A-Za-z0-9_-])"
        rf"{closers}"
        rf"(?:\([^)\s]*\))?"  # Markdown link target: [`go-libs`](https://...)
        rf"(?:/\.github/workflows/[A-Za-z0-9_./-]*)?"  # abeta-aidlc/.github/workflows/x.yml
        rf"(?:@[0-9a-fA-F]{{40}}{space}#{space}|@|{space}[:|(]?{space})"
        rf"{openers}{space}(?P<ver>{SEMVER})(?![0-9A-Za-z.])"
    )


def classify(
    mentioned: tuple[int, int, int],
    canonical: tuple[int, int, int],
    max_minor_lag: int,
    count_patches: bool = False,
) -> str | None:
    """Return why mentioned is stale against canonical, or None.

    count_patches also applies the lag to patch releases on the same minor line.
    The hub ships its gates as patch releases (v0.6.1 ... v0.6.11), so a
    reusable-workflow pin can be far behind without its minor number moving.
    """
    if mentioned > canonical:
        return "newer than any release"
    if mentioned[0] != canonical[0]:
        return "older major line"
    if canonical[1] - mentioned[1] > max_minor_lag:
        return f"more than {max_minor_lag} minor releases behind"
    if count_patches and mentioned[1] == canonical[1] and canonical[2] - mentioned[2] > max_minor_lag:
        return f"more than {max_minor_lag} patch releases behind"
    return None


def scan_text(
    repo_id: str,
    rel_path: str,
    text: str,
    canonicals: dict[str, tuple[str, tuple[int, int, int]]],
    max_minor_lag: int,
) -> list[Drift]:
    findings: list[Drift] = []
    for sibling, (canon_raw, canon) in canonicals.items():
        if sibling == repo_id:
            continue
        pattern = sibling_pattern(sibling)
        for m in pattern.finditer(text):
            raw = m.group("ver")
            mentioned = parse_semver(raw)
            if mentioned is None:
                continue
            reason = classify(mentioned, canon, max_minor_lag, count_patches=sibling == HUB_ID)
            if reason:
                line = text.count("\n", 0, m.start()) + 1
                findings.append(Drift(repo_id, rel_path, line, sibling, raw, canon_raw, reason))
    return findings


def build_canonicals(registry: dict[str, Any]) -> dict[str, tuple[str, tuple[int, int, int]]]:
    canonicals: dict[str, tuple[str, tuple[int, int, int]]] = {}
    for entry in registry["repositories"]:
        parsed = parse_semver(entry["version"])
        if parsed is None:
            raise ValueError(f"registry version for {entry['id']} is not semver: {entry['version']}")
        canonicals[entry["id"]] = (entry["version"], parsed)
    hub = parse_semver(registry["hub_version"])
    if hub is None:
        raise ValueError(f"registry hub_version is not semver: {registry['hub_version']}")
    canonicals[HUB_ID] = (registry["hub_version"], hub)
    return canonicals


def run(registry: dict[str, Any], mode: str, overrides: dict[str, Path], max_minor_lag: int) -> tuple[list[Drift], int]:
    canonicals = build_canonicals(registry)
    drift: list[Drift] = []
    scanned = 0
    for entry in registry["repositories"]:
        for rel_path in DOC_FILES:
            try:
                text = fetch_repo_file(entry, rel_path, mode, overrides)
            except FileNotFoundError:
                continue
            except urllib.error.HTTPError as exc:
                if exc.code == 404:
                    continue
                raise
            scanned += 1
            drift.extend(scan_text(entry["id"], rel_path, text, canonicals, max_minor_lag))
    return drift, scanned


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--mode", choices=("local", "remote", "auto"), default="auto")
    parser.add_argument("--registry", default=str(ROOT / "registry" / "repos.json"))
    parser.add_argument("--override-repo", action="append", default=[], metavar="ID=DIR")
    parser.add_argument("--max-minor-lag", type=int, default=2)
    parser.add_argument("--warn-only", action="store_true", help="report drift but exit 0")
    args = parser.parse_args(argv)

    if args.max_minor_lag < 0:
        print("--max-minor-lag must be >= 0", file=sys.stderr)
        return 2
    registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    try:
        overrides = parse_overrides(args.override_repo, {r["id"] for r in registry["repositories"]})
    except (ValueError, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    drift, scanned = run(registry, args.mode, overrides, args.max_minor_lag)
    for d in drift:
        print(d.render())
    print(f"==> Scanned {scanned} documentation files across {len(registry['repositories'])} repositories: {len(drift)} drifted version mention(s).")
    if drift and not args.warn_only:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
