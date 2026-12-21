#!/usr/bin/env python3
"""Unit tests for harness/check_pr_review_gate.py (Anti-Rubber-Stamp PR Review Integrity Gate)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from harness.check_pr_review_gate import evaluate_pr_review_gate, render_markdown

ROOT = Path(__file__).resolve().parent.parent
HEAD_SHA = "31ea5c516bb579beccd15ec17fae4a616f5faeff"
OLD_SHA = "5e63ffaa11112222333344445555666677778888"


class TestPRReviewGate(unittest.TestCase):
    def test_clean_pr_with_resolved_threads_and_no_blockers_passes(self) -> None:
        threads = [
            {
                "id": "PRRT_1",
                "isResolved": True,
                "isOutdated": False,
                "path": "outbox/service.go",
                "line": 188,
                "comments": {"nodes": [{"author": {"login": "reviewer1"}, "body": "**[P2]** Fixed."}]},
            }
        ]
        reviews = [
            {
                "id": "R1",
                "user": {"login": "author1", "type": "User"},
                "state": "COMMENTED",
                "commit_id": OLD_SHA,
                "submitted_at": "2026-12-21T10:00:00Z",
                "body": "Verdict: NEEDS FIXES\n**[P1]** Fix lease fencing.",
            },
            {
                "id": "R2",
                "user": {"login": "author1", "type": "User"},
                "state": "COMMENTED",
                "commit_id": HEAD_SHA,
                "submitted_at": "2026-12-21T11:00:00Z",
                "body": f"Verdict: MERGE-READY — 0 P0 · 0 P1\nReviewed commit: {HEAD_SHA}",
            },
        ]
        res = evaluate_pr_review_gate(HEAD_SHA, reviews, threads)
        self.assertEqual(res["status"], "PASS")
        self.assertEqual(res["violations"], [])
        self.assertIn("PASS", render_markdown(res))

    def test_fails_on_unresolved_non_outdated_thread_even_with_approval(self) -> None:
        threads = [
            {
                "id": "PRRT_open",
                "isResolved": False,
                "isOutdated": False,
                "path": "mock/extended_server.go",
                "line": 295,
                "comments": {"nodes": [{"author": {"login": "alice"}, "body": "Bound upload size."}]},
            }
        ]
        reviews = [
            {
                "id": "R_approve",
                "user": {"login": "github-actions[bot]", "type": "Bot"},
                "state": "APPROVED",
                "commit_id": HEAD_SHA,
                "submitted_at": "2026-12-21T12:00:00Z",
                "body": "APPROVED BY MODULE CODE-OWNER AGENTS",
            }
        ]
        res = evaluate_pr_review_gate(HEAD_SHA, reviews, threads)
        self.assertEqual(res["status"], "FAIL")
        self.assertEqual([v["rule"] for v in res["violations"]], ["unresolved-review-thread"])

    def test_allows_unresolved_outdated_thread_by_default_and_blocks_with_flag(self) -> None:
        threads = [
            {
                "id": "PRRT_old",
                "isResolved": False,
                "isOutdated": True,
                "path": "old_file.go",
                "line": 12,
                "comments": {"nodes": [{"author": {"login": "bob"}, "body": "Old comment."}]},
            }
        ]
        res_default = evaluate_pr_review_gate(HEAD_SHA, [], threads)
        self.assertEqual(res_default["status"], "PASS")
        self.assertEqual(res_default["summary"]["unresolved_outdated_threads"], 1)
        self.assertEqual(len(res_default["advisories"]), 1)

        res_strict = evaluate_pr_review_gate(HEAD_SHA, [], threads, fail_on_outdated=True)
        self.assertEqual(res_strict["status"], "FAIL")
        self.assertEqual([v["rule"] for v in res_strict["violations"]], ["unresolved-outdated-thread"])

    def test_fails_on_active_non_bot_changes_requested_not_cleared_by_comment(self) -> None:
        reviews = [
            {
                "id": "R1",
                "user": {"login": "sec-reviewer", "type": "User"},
                "state": "CHANGES_REQUESTED",
                "commit_id": OLD_SHA,
                "submitted_at": "2026-12-21T09:00:00Z",
                "body": "Please fix SSRF validation.",
            },
            {
                "id": "R2",
                "user": {"login": "sec-reviewer", "type": "User"},
                "state": "COMMENTED",
                "commit_id": HEAD_SHA,
                "submitted_at": "2026-12-21T09:30:00Z",
                "body": "Thanks, checking now.",
            },
            {
                "id": "R3",
                "user": {"login": "ci-bot[bot]", "type": "Bot"},
                "state": "CHANGES_REQUESTED",
                "commit_id": HEAD_SHA,
                "submitted_at": "2026-12-21T09:40:00Z",
                "body": "Bot warning ignored for Rule 2.",
            },
        ]
        res = evaluate_pr_review_gate(HEAD_SHA, reviews, [])
        self.assertEqual(res["status"], "FAIL")
        self.assertEqual([v["rule"] for v in res["violations"]], ["active-changes-requested"])
        self.assertIn("@sec-reviewer", res["violations"][0]["subject"])

    def test_non_bot_changes_requested_cleared_by_newer_approved_or_dismissed(self) -> None:
        for clearing_state in ("APPROVED", "DISMISSED"):
            reviews = [
                {
                    "id": "R1",
                    "user": {"login": "sec-reviewer", "type": "User"},
                    "state": "CHANGES_REQUESTED",
                    "commit_id": OLD_SHA,
                    "submitted_at": "2026-12-21T09:00:00Z",
                    "body": "Needs change.",
                },
                {
                    "id": "R2",
                    "user": {"login": "sec-reviewer", "type": "User"},
                    "state": clearing_state,
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-21T10:00:00Z",
                    "body": "Looks good now.",
                },
            ]
            res = evaluate_pr_review_gate(HEAD_SHA, reviews, [])
            self.assertEqual(res["status"], "PASS", f"Expected PASS when cleared by {clearing_state}")

    def test_fails_on_blocking_self_review_markers_on_current_head(self) -> None:
        blocking_bodies = [
            "## Self-Review\n**Verdict: NEEDS FIXES**\nFix lease check.",
            "## Audit\nVERDICT: BLOCK\nCannot ship yet.",
            "Found **[P0]** auth bypass in handler.go.",
            "Found **[P1 - Security]** missing MaxBytesReader.",
            "- [BLOCKING] Unbounded read on request body.",
        ]
        for body in blocking_bodies:
            reviews = [
                {
                    "id": "R_self",
                    "user": {"login": "maintainer", "type": "User"},
                    "state": "COMMENTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-21T10:00:00Z",
                    "body": body,
                }
            ]
            res = evaluate_pr_review_gate(HEAD_SHA, reviews, [])
            self.assertEqual(res["status"], "FAIL", f"Expected FAIL for body: {body}")
            self.assertEqual([v["rule"] for v in res["violations"]], ["blocking-review-on-head"])

    def test_rubber_stamp_approval_without_confirmation_does_not_clear_blocking_head_review(self) -> None:
        reviews = [
            {
                "id": "R_self",
                "user": {"login": "maintainer", "type": "User"},
                "state": "COMMENTED",
                "commit_id": HEAD_SHA,
                "submitted_at": "2026-12-21T10:00:00Z",
                "body": "Verdict: NEEDS FIXES\n**[P1]** Fix bounds.",
            },
            {
                "id": "R_bot",
                "user": {"login": "owner-agent[bot]", "type": "Bot"},
                "state": "APPROVED",
                "commit_id": HEAD_SHA,
                "submitted_at": "2026-12-21T10:05:00Z",
                "body": "APPROVED BY MODULE CODE-OWNER AGENTS",
            },
        ]
        res = evaluate_pr_review_gate(HEAD_SHA, reviews, [])
        self.assertEqual(res["status"], "FAIL")
        self.assertEqual([v["rule"] for v in res["violations"]], ["blocking-review-on-head"])

    def test_newer_confirmation_on_same_head_clears_blocking_review(self) -> None:
        confirmation_bodies = [
            f"All items resolved — Verdict: MERGE-READY\nReviewed commit: {HEAD_SHA}",
            f"Verified clean. LGTM!\nReviewed commit: {HEAD_SHA[:12]}",
            f"Re-audit complete: 0 P0 · 0 P1 · 0 P2\nReviewed commit: {HEAD_SHA}",
        ]
        for confirm_body in confirmation_bodies:
            reviews = [
                {
                    "id": "R1",
                    "user": {"login": "maintainer", "type": "User"},
                    "state": "COMMENTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-21T10:00:00Z",
                    "body": "Verdict: NEEDS FIXES\n**[P0]** Check verified.",
                },
                {
                    "id": "R2",
                    "user": {"login": "maintainer", "type": "User"},
                    "state": "COMMENTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-21T10:15:00Z",
                    "body": confirm_body,
                },
            ]
            res = evaluate_pr_review_gate(HEAD_SHA, reviews, [])
            self.assertEqual(res["status"], "PASS", f"Expected PASS for confirmation: {confirm_body}")

    def test_confirmation_citing_stale_commit_or_containing_blocking_marker_is_rejected(self) -> None:
        stale_reviews = [
            {
                "id": "R1",
                "user": {"login": "maintainer", "type": "User"},
                "state": "COMMENTED",
                "commit_id": HEAD_SHA,
                "submitted_at": "2026-12-21T10:00:00Z",
                "body": "Verdict: NEEDS FIXES",
            },
            {
                "id": "R2",
                "user": {"login": "maintainer", "type": "User"},
                "state": "COMMENTED",
                "commit_id": HEAD_SHA,
                "submitted_at": "2026-12-21T10:10:00Z",
                "body": f"MERGE-READY\nReviewed commit: {OLD_SHA}",
            },
        ]
        self.assertEqual(evaluate_pr_review_gate(HEAD_SHA, stale_reviews, [])["status"], "FAIL")

        contradictory_reviews = [
            {
                "id": "R1",
                "user": {"login": "maintainer", "type": "User"},
                "state": "COMMENTED",
                "commit_id": HEAD_SHA,
                "submitted_at": "2026-12-21T10:00:00Z",
                "body": "0 P0 · 0 P1? No, still **[P1]** open. LGTM otherwise.",
            }
        ]
        self.assertEqual(evaluate_pr_review_gate(HEAD_SHA, contradictory_reviews, [])["status"], "FAIL")

    def test_cli_offline_json_exit_codes(self) -> None:
        script = str(ROOT / "harness" / "check_pr_review_gate.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            failing = tmp_path / "fail.json"
            failing.write_text(
                json.dumps(
                    {
                        "headRefOid": HEAD_SHA,
                        "reviews": [
                            {
                                "id": "R1",
                                "author": {"login": "maintainer"},
                                "state": "COMMENTED",
                                "commit": {"oid": HEAD_SHA},
                                "submittedAt": "2026-12-21T10:00:00Z",
                                "body": "**Verdict: NEEDS FIXES**",
                            }
                        ],
                        "reviewThreads": {"nodes": []},
                    }
                ),
                encoding="utf-8",
            )
            bad = subprocess.run(
                [sys.executable, script, "--input", str(failing), "--format", "json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(bad.returncode, 1)
            parsed_bad = json.loads(bad.stdout)
            self.assertEqual(parsed_bad["status"], "FAIL")

            passing = tmp_path / "pass.json"
            passing.write_text(
                json.dumps(
                    {
                        "headRefOid": HEAD_SHA,
                        "reviews": [
                            {
                                "id": "R1",
                                "author": {"login": "maintainer"},
                                "state": "COMMENTED",
                                "commit": {"oid": HEAD_SHA},
                                "submittedAt": "2026-12-21T10:15:00Z",
                                "body": f"0 P0 · 0 P1 — MERGE-READY\nReviewed commit: {HEAD_SHA}",
                            }
                        ],
                        "reviewThreads": {"nodes": []},
                    }
                ),
                encoding="utf-8",
            )
            ok = subprocess.run(
                [sys.executable, script, "--input", str(passing), "--format", "markdown"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("**PASS**", ok.stdout)


if __name__ == "__main__":
    unittest.main()
