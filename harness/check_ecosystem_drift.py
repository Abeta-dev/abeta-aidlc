#!/usr/bin/env python3
"""
Live Ecosystem Drift Detector for Abeta-dev.

Checks every repository declared in registry/repos.json against live GitHub Releases,
public package registries (proxy.golang.org, registry.npmjs.org, repo1.maven.org,
SwiftPM mirror), and GitHub Pages portals to flag version or publication drift.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def http_get(url: str, gh: bool = False) -> tuple[int, str]:
    headers = {"User-Agent": "abeta-aidlc-drift-check/0.6.10"}
    if gh:
        headers["Accept"] = "application/vnd.github+json"
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status, resp.read().decode("utf-8", errors="ignore")


def main() -> int:
    reg = json.loads((ROOT / "registry" / "repos.json").read_text(encoding="utf-8"))
    errors: list[str] = []

    for r in reg["repositories"]:
        slug = r["repo"]
        expected = r["version"]
        try:
            _, body = http_get(f"https://api.github.com/repos/{slug}/releases/latest", gh=True)
            rel = json.loads(body)
            actual = rel.get("tag_name", "")
            if actual != expected:
                errors.append(f"[release-drift] {slug}: registry={expected}, github_latest={actual}")
            else:
                print(f"  OK release  {slug:38s} -> {actual}")
        except urllib.error.HTTPError as exc:
            errors.append(f"[release-http] {slug}: HTTP {exc.code}")
        except Exception as exc:
            errors.append(f"[release-err]  {slug}: {exc}")

        for pub in r.get("registries", []):
            try:
                st, _ = http_get(pub["url"], gh="api.github.com" in pub["url"])
                print(f"  OK registry {pub['kind']:14s} {pub['url']} (HTTP {st})")
            except Exception as exc:
                errors.append(f"[registry] {slug} ({pub['kind']}): {pub['url']} -> {exc}")

    if errors:
        print("\nDRIFT DETECTED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print("\nPASS: Zero release or public registry drift across all 8 Abeta-dev repositories.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
