#!/usr/bin/env python3
"""Tests for the cross-repo docs version-drift guard and the harness fetch retry."""

from __future__ import annotations

import http.client
import io
import json
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "harness"))

import check_docs_drift  # noqa: E402
import wire_parity_check  # noqa: E402

CANONICALS = {
    "kmp": ("v0.13.0", (0, 13, 0)),
    "go-libs": ("v0.25.0", (0, 25, 0)),
    "go-app-kit": ("v0.28.0", (0, 28, 0)),
    "abeta-aidlc": ("v0.6.11", (0, 6, 11)),
}


class ScanTextTests(unittest.TestCase):
    def scan(self, text: str, repo: str = "cloud-native-observability", lag: int = 2) -> list[check_docs_drift.Drift]:
        return check_docs_drift.scan_text(repo, "README.md", text, CANONICALS, lag)

    def test_flags_stale_sibling_versions_in_common_forms(self) -> None:
        text = (
            "- go-libs v0.10.0 — 50 packages\n"
            "- **`go-app-kit@v0.9.3`** (engines)\n"
            "| `go-libs` | `v0.11.0` |\n"
            "Uses go-libs: v0.12.0 for retries\n"
        )
        drift = self.scan(text)
        self.assertEqual([(d.sibling, d.mentioned, d.line) for d in drift], [
            ("go-libs", "v0.10.0", 1),
            ("go-libs", "v0.11.0", 3),
            ("go-libs", "v0.12.0", 4),
            ("go-app-kit", "v0.9.3", 2),
        ])
        self.assertTrue(all("behind" in d.reason for d in drift))

    def test_markdown_table_link_cell(self) -> None:
        text = "| [`Abeta-dev/go-libs`](https://github.com/Abeta-dev/go-libs) | **`v0.20.0`** | Go |\n"
        drift = self.scan(text)
        self.assertEqual([(d.sibling, d.mentioned) for d in drift], [("go-libs", "v0.20.0")])

    def test_allows_recent_versions_within_lag(self) -> None:
        text = "Pins go-libs@v0.24.0 and go-app-kit v0.26.0; go-libs v0.25.0 is current.\n"
        self.assertEqual(self.scan(text), [])

    def test_flags_versions_newer_than_any_release(self) -> None:
        drift = self.scan("Requires go-libs@v0.26.0\n")
        self.assertEqual(len(drift), 1)
        self.assertEqual(drift[0].reason, "newer than any release")

    def test_flags_older_major_line(self) -> None:
        canon = {"go-libs": ("v1.2.0", (1, 2, 0))}
        drift = check_docs_drift.scan_text("x", "README.md", "go-libs v0.99.0\n", canon, 2)
        self.assertEqual(drift[0].reason, "older major line")

    def test_ignores_own_repo_and_longer_identifiers(self) -> None:
        self.assertEqual(self.scan("go-libs v0.1.0 history\n", repo="go-libs"), [])
        self.assertEqual(self.scan("my-go-libs v0.1.0 and go-libs-fork v0.1.0\n"), [])

    def test_hub_workflow_pin_is_checked(self) -> None:
        text = "uses: Abeta-dev/abeta-aidlc/.github/workflows/reusable-hygiene-gate.yml@v0.2.0\n"
        drift = self.scan(text)
        self.assertEqual([(d.sibling, d.mentioned) for d in drift], [("abeta-aidlc", "v0.2.0")])

    def test_zero_lag_flags_any_older_minor(self) -> None:
        self.assertEqual(len(self.scan("go-libs v0.24.0\n", lag=0)), 1)

    def test_sha_pinned_workflow_with_version_comment(self) -> None:
        text = (
            "      uses: Abeta-dev/abeta-aidlc/.github/workflows/reusable-hygiene-gate.yml"
            "@7b0e04b80dad515fc6080236b29efd31840fd38a # v0.6.1\n"
            "      uses: Abeta-dev/abeta-aidlc/.github/workflows/reusable-wire-parity.yml"
            "@7b0e04b80dad515fc6080236b29efd31840fd38a #v0.6.10\n"
        )
        drift = self.scan(text)
        self.assertEqual([(d.sibling, d.mentioned, d.line) for d in drift], [("abeta-aidlc", "v0.6.1", 1)])

    def test_go_submodule_path_is_not_compared_with_root_version(self) -> None:
        # kmp/bff is versioned on its own (bff/v0.11.4), so it is not kmp v0.11.
        self.assertEqual(self.scan("require github.com/abeta-dev/kmp/bff@v0.11.4\n"), [])
        self.assertEqual(len(self.scan("Uses kmp@v0.9.0 on Android\n")), 1)

    def test_doc_files_cover_llm_manifests_and_portals(self) -> None:
        for path in ("docs/site/index.html", "llms-full.txt", "public/llms.txt",
                     "public/llms-full.txt", ".github/copilot-instructions.md"):
            self.assertIn(path, check_docs_drift.DOC_FILES)

    def test_sibling_pattern_is_cached(self) -> None:
        self.assertIs(check_docs_drift.sibling_pattern("go-libs"), check_docs_drift.sibling_pattern("go-libs"))


class MainTests(unittest.TestCase):
    def make_registry(self, tmp: Path) -> Path:
        obs = tmp / "obs"
        obs.mkdir()
        (obs / "README.md").write_text("Built on go-libs v0.10.0\n", encoding="utf-8")
        (obs / "CHANGELOG.md").write_text("go-libs v0.1.0 was the first pin\n", encoding="utf-8")
        libs = tmp / "libs"
        libs.mkdir()
        (libs / "llms.txt").write_text("Sibling: cloud-native-observability v0.7.2\n", encoding="utf-8")
        registry = {
            "hub_version": "v0.6.11",
            "repositories": [
                {"id": "go-libs", "repo": "Abeta-dev/go-libs", "version": "v0.25.0", "local_rel_path": str(libs)},
                {
                    "id": "cloud-native-observability",
                    "repo": "Abeta-dev/cloud-native-observability",
                    "version": "v0.7.2",
                    "local_rel_path": str(obs),
                },
            ],
        }
        path = tmp / "repos.json"
        path.write_text(json.dumps(registry), encoding="utf-8")
        return path

    def run_main(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with unittest.mock.patch("sys.stdout", out):
            code = check_docs_drift.main(list(args))
        return code, out.getvalue()

    def test_local_mode_reports_drift_and_skips_changelog(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg = self.make_registry(Path(tmp))
            code, out = self.run_main("--mode", "local", "--registry", str(reg))
        self.assertEqual(code, 1)
        self.assertIn("cloud-native-observability:README.md:1: go-libs v0.10.0", out)
        self.assertNotIn("CHANGELOG", out)
        self.assertIn("1 drifted version mention(s)", out)

    def test_warn_only_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg = self.make_registry(Path(tmp))
            code, out = self.run_main("--mode", "local", "--registry", str(reg), "--warn-only")
        self.assertEqual(code, 0)
        self.assertIn("[docs-drift]", out)

    def test_override_repo_and_bad_lag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            reg = self.make_registry(tmp_path)
            fixed = tmp_path / "fixed"
            fixed.mkdir()
            (fixed / "README.md").write_text("Built on go-libs v0.25.0\n", encoding="utf-8")
            code, out = self.run_main(
                "--mode", "local", "--registry", str(reg), "--override-repo", f"cloud-native-observability={fixed}"
            )
            self.assertEqual(code, 0, out)
            self.assertEqual(self.run_main("--registry", str(reg), "--max-minor-lag", "-1")[0], 2)
            self.assertEqual(self.run_main("--registry", str(reg), "--override-repo", "nope=/tmp")[0], 2)

    def test_cli_entrypoint_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg = self.make_registry(Path(tmp))
            proc = subprocess.run(
                [sys.executable, str(ROOT / "harness" / "check_docs_drift.py"), "--mode", "local", "--registry", str(reg)],
                capture_output=True,
                text=True,
                timeout=30,
            )
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("go-libs v0.10.0", proc.stdout)


class FetchRetryTests(unittest.TestCase):
    def http_error(self, code: int) -> urllib.error.HTTPError:
        return urllib.error.HTTPError("https://example.invalid", code, "err", {}, None)

    def test_retries_transient_5xx_then_succeeds(self) -> None:
        ok = unittest.mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b"body"
        sleeps: list[float] = []
        with unittest.mock.patch("urllib.request.urlopen", side_effect=[self.http_error(503), urllib.error.URLError("reset"), ok]):
            data = wire_parity_check._fetch_with_retry("https://example.invalid", sleep=sleeps.append)
        self.assertEqual(data, b"body")
        self.assertEqual(sleeps, [1.0, 2.0])

    def test_retries_errors_raised_while_reading_the_body(self) -> None:
        def reading(exc: BaseException) -> unittest.mock.MagicMock:
            resp = unittest.mock.MagicMock()
            resp.__enter__.return_value.read.side_effect = exc
            return resp

        ok = unittest.mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b"body"
        sleeps: list[float] = []
        side = [
            reading(TimeoutError("read timed out")),
            reading(http.client.RemoteDisconnected("closed")),
            reading(ConnectionResetError("reset")),
            ok,
        ]
        with unittest.mock.patch("urllib.request.urlopen", side_effect=side):
            data = wire_parity_check._fetch_with_retry("https://example.invalid", sleep=sleeps.append)
        self.assertEqual(data, b"body")
        self.assertEqual(sleeps, [1.0, 2.0, 4.0])

    def test_incomplete_read_is_raised_after_max_attempts(self) -> None:
        resp = unittest.mock.MagicMock()
        resp.__enter__.return_value.read.side_effect = http.client.IncompleteRead(b"par")
        sleeps: list[float] = []
        with unittest.mock.patch("urllib.request.urlopen", return_value=resp):
            with self.assertRaises(http.client.IncompleteRead):
                wire_parity_check._fetch_with_retry("https://example.invalid", sleep=sleeps.append)
        self.assertEqual(len(sleeps), wire_parity_check.RETRY_ATTEMPTS - 1)

    def test_does_not_retry_404(self) -> None:
        sleeps: list[float] = []
        with unittest.mock.patch("urllib.request.urlopen", side_effect=self.http_error(404)):
            with self.assertRaises(urllib.error.HTTPError):
                wire_parity_check._fetch_with_retry("https://example.invalid", sleep=sleeps.append)
        self.assertEqual(sleeps, [])

    def test_gives_up_after_max_attempts(self) -> None:
        sleeps: list[float] = []
        errors = [self.http_error(503)] * wire_parity_check.RETRY_ATTEMPTS
        with unittest.mock.patch("urllib.request.urlopen", side_effect=errors):
            with self.assertRaises(urllib.error.HTTPError):
                wire_parity_check._fetch_with_retry("https://example.invalid", sleep=sleeps.append)
        self.assertEqual(len(sleeps), wire_parity_check.RETRY_ATTEMPTS - 1)


if __name__ == "__main__":
    unittest.main()
