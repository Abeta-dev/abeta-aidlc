#!/usr/bin/env python3
"""
Abeta-dev Anti-Rubber-Stamp PR Review Integrity Gate (Zero External Dependencies).

Deterministically prevents PRs from appearing merge-ready or rubber-stamped while
review concerns remain open. Exits non-zero (1) if ANY of the following holds:
  1. Any non-outdated GraphQL review thread is unresolved
     (`isResolved == false && isOutdated == false`).
  2. Any non-bot reviewer currently holds an active `CHANGES_REQUESTED` review
     (a subsequent `COMMENTED` review does NOT clear `CHANGES_REQUESTED`; only
     a newer `APPROVED` or `DISMISSED` review from that reviewer clears it).
  3. Any non-dismissed review on the current `headRefOid` contains blocking
     review / self-review markers (`NEEDS FIXES`, `VERDICT: BLOCK`, `**[P0`,
     `**[P1`, or line-leading `[P0]` / `[P1]` / `[BLOCKING]`) without a
     strictly newer non-blocking confirmation review on the exact same
     `headRefOid` confirming `MERGE-READY`, `LGTM`, or both `0 P0` and `0 P1`.

Works both offline against JSON fixtures (`--input` or `--reviews-file` /
`--threads-file` + `--head-sha`) and live against GitHub via `gh api`
(`--repo owner/name --pr <number>`).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

REPO_SLUG_RX = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
HEX_SHA_RX = re.compile(r"^[0-9a-fA-F]{7,40}$")
REVIEWED_COMMIT_RX = re.compile(r"(?i)\bReviewed\s+commit\s*:\s*`?([0-9a-f]{7,40})`?")

BLOCKING_MARKER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("NEEDS FIXES", re.compile(r"(?i)\bNEEDS\s+FIXES\b")),
    ("VERDICT: BLOCK", re.compile(r"(?i)\bVERDICT\s*:\s*\*{0,2}\s*BLOCK(?:ED|ING)?\b")),
    ("**[P0", re.compile(r"(?i)\*\*\s*\[P0\b")),
    ("**[P1", re.compile(r"(?i)\*\*\s*\[P1\b")),
    (
        "[P0]/[P1]/[BLOCKING] finding",
        re.compile(r"(?im)^\s*(?:[-*]\s*|\d+\.\s*)?(?:\*\*)?\[(?:P0|P1|BLOCKING)\b"),
    ),
)

CONFIRM_MERGE_READY_RX = re.compile(r"(?i)\bMERGE-READY\b")
CONFIRM_LGTM_RX = re.compile(r"(?i)\bLGTM\b")
CONFIRM_ZERO_P0_RX = re.compile(r"(?i)\b0\s+\*{0,2}P0\*{0,2}\b")
CONFIRM_ZERO_P1_RX = re.compile(r"(?i)\b0\s+\*{0,2}P1\*{0,2}\b")

GRAPHQL_PR_THREADS_QUERY = """
query($owner:String!, $name:String!, $number:Int!, $cursor:String) {
  repository(owner:$owner, name:$name) {
    pullRequest(number:$number) {
      headRefOid
      reviewThreads(first:100, after:$cursor) {
        pageInfo {
          hasNextPage
          endCursor
        }
        nodes {
          id
          isResolved
          isOutdated
          path
          line
          comments(first:1) {
            nodes {
              author { login }
              body
              createdAt
            }
          }
        }
      }
    }
  }
}
"""


@dataclass(frozen=True)
class GateViolation:
    rule: str
    severity: str
    subject: str
    message: str
    remediation: str


@dataclass(frozen=True)
class NormalizedReview:
    review_id: str
    author_login: str
    is_bot: bool
    state: str
    commit_id: str
    submitted_at: str
    body: str
    order: int


def sha_matches(candidate: str, head_sha: str) -> bool:
    cand = (candidate or "").strip().lower()
    head = (head_sha or "").strip().lower()
    if not cand or not head:
        return False
    if not HEX_SHA_RX.match(cand) or not HEX_SHA_RX.match(head):
        return cand == head
    if len(cand) <= len(head):
        return head.startswith(cand)
    return cand.startswith(head)


def extract_blocking_markers(body: str) -> list[str]:
    if not body:
        return []
    matched: list[str] = []
    for label, rx in BLOCKING_MARKER_PATTERNS:
        if rx.search(body):
            matched.append(label)
    return matched


def has_confirmation_signal(body: str) -> bool:
    if not body:
        return False
    if CONFIRM_MERGE_READY_RX.search(body) or CONFIRM_LGTM_RX.search(body):
        return True
    return bool(CONFIRM_ZERO_P0_RX.search(body) and CONFIRM_ZERO_P1_RX.search(body))


def _is_bot_author(login: str, user_type: str) -> bool:
    if user_type.lower() == "bot":
        return True
    return login.lower().endswith("[bot]")


def normalize_reviews(raw_reviews: list[dict[str, Any]]) -> list[NormalizedReview]:
    normalized: list[NormalizedReview] = []
    for idx, item in enumerate(raw_reviews):
        if not isinstance(item, dict):
            continue
        user = item.get("user") or item.get("author") or {}
        if not isinstance(user, dict):
            user = {}
        login = str(user.get("login") or "unknown").strip() or "unknown"
        user_type = str(user.get("type") or user.get("__typename") or "").strip()
        commit_obj = item.get("commit")
        commit_id = str(
            item.get("commit_id")
            or item.get("commitId")
            or (commit_obj.get("oid") if isinstance(commit_obj, dict) else "")
            or ""
        ).strip()
        submitted_at = str(
            item.get("submitted_at")
            or item.get("submittedAt")
            or item.get("created_at")
            or item.get("createdAt")
            or ""
        ).strip()
        normalized.append(
            NormalizedReview(
                review_id=str(item.get("id") or f"review-{idx}"),
                author_login=login,
                is_bot=_is_bot_author(login, user_type),
                state=str(item.get("state") or "").strip().upper(),
                commit_id=commit_id,
                submitted_at=submitted_at,
                body=str(item.get("body") or ""),
                order=idx,
            )
        )
    normalized.sort(key=lambda r: (r.submitted_at, r.order))
    return normalized


def _thread_first_comment(thread: dict[str, Any]) -> tuple[str, str]:
    comments = thread.get("comments")
    nodes: list[Any] = []
    if isinstance(comments, dict):
        nodes = comments.get("nodes") or []
    elif isinstance(comments, list):
        nodes = comments
    if not nodes or not isinstance(nodes[0], dict):
        return "unknown", ""
    first = nodes[0]
    author = first.get("author") or first.get("user") or {}
    login = str(author.get("login") if isinstance(author, dict) else "unknown") or "unknown"
    snippet = " ".join(str(first.get("body") or "").split())[:120]
    return login, snippet


def _review_applies_to_head(rev: NormalizedReview, head_sha: str) -> bool:
    if not head_sha:
        return False
    if rev.commit_id:
        return sha_matches(rev.commit_id, head_sha)
    footer_matches = REVIEWED_COMMIT_RX.findall(rev.body)
    return any(sha_matches(sha, head_sha) for sha in footer_matches)


def _is_valid_head_confirmation(rev: NormalizedReview, head_sha: str) -> bool:
    if rev.state in {"CHANGES_REQUESTED", "DISMISSED", "PENDING"}:
        return False
    if not _review_applies_to_head(rev, head_sha):
        return False
    if extract_blocking_markers(rev.body):
        return False
    footer_shas = REVIEWED_COMMIT_RX.findall(rev.body)
    if footer_shas and not all(sha_matches(sha, head_sha) for sha in footer_shas):
        return False
    return has_confirmation_signal(rev.body)


def evaluate_pr_review_gate(
    head_sha: str,
    reviews: list[dict[str, Any]],
    review_threads: list[dict[str, Any]],
    *,
    fail_on_outdated: bool = False,
) -> dict[str, Any]:
    violations: list[GateViolation] = []
    advisories: list[str] = []

    # Rule 1: Unresolved non-outdated review threads
    unresolved_active = 0
    unresolved_outdated = 0
    for idx, thread in enumerate(review_threads):
        if not isinstance(thread, dict):
            continue
        is_resolved = bool(thread.get("isResolved", False))
        is_outdated = bool(thread.get("isOutdated", False))
        if is_resolved:
            continue
        tid = str(thread.get("id") or f"thread-{idx}")
        path = str(thread.get("path") or "<unknown>")
        line = thread.get("line")
        loc = f"{path}:{line}" if line is not None else path
        author, snippet = _thread_first_comment(thread)
        if not is_outdated:
            unresolved_active += 1
            violations.append(
                GateViolation(
                    rule="unresolved-review-thread",
                    severity="BLOCKING",
                    subject=f"{loc} ({tid})",
                    message=f"Unresolved non-outdated review thread by @{author}: {snippet or '(empty body)'}",
                    remediation="Fix the review concern, reply with the fix commit SHA, and resolve the thread.",
                )
            )
        else:
            unresolved_outdated += 1
            msg = f"Unresolved outdated thread {tid} at {loc} by @{author}"
            if fail_on_outdated:
                violations.append(
                    GateViolation(
                        rule="unresolved-outdated-thread",
                        severity="BLOCKING",
                        subject=f"{loc} ({tid})",
                        message=msg,
                        remediation="Verify the outdated thread is addressed and mark it resolved.",
                    )
                )
            else:
                advisories.append(msg)

    norm_reviews = normalize_reviews(reviews)

    # Rule 2: Active CHANGES_REQUESTED by any non-bot reviewer
    active_by_reviewer: dict[str, NormalizedReview] = {}
    for rev in norm_reviews:
        if rev.is_bot or rev.state == "PENDING":
            continue
        if rev.state in {"CHANGES_REQUESTED", "APPROVED", "DISMISSED"}:
            active_by_reviewer[rev.author_login.lower()] = rev

    active_changes_requested = 0
    for rev in sorted(active_by_reviewer.values(), key=lambda r: r.author_login.lower()):
        if rev.state == "CHANGES_REQUESTED":
            active_changes_requested += 1
            violations.append(
                GateViolation(
                    rule="active-changes-requested",
                    severity="BLOCKING",
                    subject=f"@{rev.author_login} ({rev.review_id})",
                    message=(
                        f"Non-bot reviewer @{rev.author_login} holds active CHANGES_REQUESTED "
                        f"(submitted_at={rev.submitted_at or 'unknown'})."
                    ),
                    remediation="Address all requested changes and obtain a fresh approval or dismissal.",
                )
            )

    # Rule 3: Blocking review / self-review markers on current headRefOid without newer confirmation
    blocking_head_reviews: list[tuple[int, NormalizedReview, list[str]]] = []
    head_reviews = [
        rev
        for rev in norm_reviews
        if rev.state not in {"DISMISSED", "PENDING"} and _review_applies_to_head(rev, head_sha)
    ]
    for pos, rev in enumerate(head_reviews):
        markers = extract_blocking_markers(rev.body)
        if markers:
            blocking_head_reviews.append((pos, rev, markers))

    unconfirmed_blocking_head = 0
    if blocking_head_reviews:
        last_pos, last_blocking, last_markers = blocking_head_reviews[-1]
        confirmed = any(
            _is_valid_head_confirmation(candidate, head_sha)
            for candidate in head_reviews[last_pos + 1 :]
        )
        if not confirmed:
            unconfirmed_blocking_head = len(blocking_head_reviews)
            markers_str = ", ".join(last_markers)
            violations.append(
                GateViolation(
                    rule="blocking-review-on-head",
                    severity="BLOCKING",
                    subject=f"@{last_blocking.author_login} ({last_blocking.review_id})",
                    message=(
                        f"Review on current HEAD `{head_sha[:12]}` contains blocking marker(s) "
                        f"[{markers_str}] without a strictly newer non-blocking confirmation review "
                        f"(`MERGE-READY` / `LGTM` / `0 P0` + `0 P1`) on the exact same commit."
                    ),
                    remediation=(
                        "Fix all blocking findings, push the fix commit (or verify zero open issues), "
                        "and post a confirmation review (`event: COMMENT`) citing `MERGE-READY` or `0 P0` + `0 P1` "
                        f"and `Reviewed commit: {head_sha}`."
                    ),
                )
            )

    return {
        "status": "FAIL" if violations else "PASS",
        "head_sha": head_sha,
        "summary": {
            "total_threads": len(review_threads),
            "unresolved_active_threads": unresolved_active,
            "unresolved_outdated_threads": unresolved_outdated,
            "total_reviews": len(norm_reviews),
            "active_changes_requested": active_changes_requested,
            "unconfirmed_blocking_head_reviews": unconfirmed_blocking_head,
            "violation_count": len(violations),
        },
        "violations": [asdict(v) for v in violations],
        "advisories": advisories,
    }


def _extract_list(payload: Any, *keys: str) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        # Flatten paginated gh --slurp output (list of lists)
        if payload and all(isinstance(el, list) for el in payload):
            flat: list[dict[str, Any]] = []
            for sub in payload:
                flat.extend(item for item in sub if isinstance(item, dict))
            return flat
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        pr = (
            payload.get("data", {})
            .get("repository", {})
            .get("pullRequest", {})
            if isinstance(payload.get("data"), dict)
            else None
        )
        source = pr if isinstance(pr, dict) and pr else payload
        for key in keys:
            val = source.get(key)
            if isinstance(val, list):
                return [item for item in val if isinstance(item, dict)]
            if isinstance(val, dict) and isinstance(val.get("nodes"), list):
                return [item for item in val["nodes"] if isinstance(item, dict)]
    return []


def _extract_head_sha(payload: Any) -> str:
    if not isinstance(payload, dict):
        return ""
    if isinstance(payload.get("data"), dict):
        pr = payload["data"].get("repository", {}).get("pullRequest", {})
        if isinstance(pr, dict) and pr.get("headRefOid"):
            return str(pr["headRefOid"]).strip()
    for key in ("headRefOid", "head_sha", "headSha"):
        if payload.get(key):
            return str(payload[key]).strip()
    head = payload.get("head")
    if isinstance(head, dict) and head.get("sha"):
        return str(head["sha"]).strip()
    return ""


def fetch_github_pr_review_data(repo: str, pr_number: int) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    if not REPO_SLUG_RX.match(repo):
        raise ValueError(f"Invalid repository slug: {repo!r}")
    if pr_number <= 0:
        raise ValueError(f"PR number must be positive, got {pr_number}")

    owner, name = repo.split("/", 1)
    head_sha = ""
    threads: list[dict[str, Any]] = []
    cursor: str | None = None

    while True:
        cmd = [
            "gh",
            "api",
            "graphql",
            "-f",
            f"query={GRAPHQL_PR_THREADS_QUERY}",
            "-f",
            f"owner={owner}",
            "-f",
            f"name={name}",
            "-F",
            f"number={pr_number}",
        ]
        if cursor:
            cmd.extend(["-f", f"cursor={cursor}"])
        proc = subprocess.run(cmd, capture_output=True, text=True, shell=False)
        if proc.returncode != 0:
            raise RuntimeError(f"gh api graphql failed: {proc.stderr.strip()}")
        data = json.loads(proc.stdout)
        pr = data.get("data", {}).get("repository", {}).get("pullRequest")
        if not isinstance(pr, dict):
            raise RuntimeError(f"Pull request {repo}#{pr_number} not found in GraphQL response")
        head_sha = str(pr.get("headRefOid") or head_sha).strip()
        rt = pr.get("reviewThreads") or {}
        threads.extend(n for n in (rt.get("nodes") or []) if isinstance(n, dict))
        page_info = rt.get("pageInfo") or {}
        if not page_info.get("hasNextPage") or not page_info.get("endCursor"):
            break
        cursor = str(page_info["endCursor"])

    rev_proc = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", f"repos/{owner}/{name}/pulls/{pr_number}/reviews?per_page=100"],
        capture_output=True,
        text=True,
        shell=False,
    )
    if rev_proc.returncode != 0:
        raise RuntimeError(f"gh api reviews failed: {rev_proc.stderr.strip()}")
    reviews = _extract_list(json.loads(rev_proc.stdout or "[]"), "reviews")
    return head_sha, reviews, threads


def render_markdown(report: dict[str, Any]) -> str:
    s = report["summary"]
    head_display = report["head_sha"][:12] if report["head_sha"] else "<unspecified>"
    lines = [
        f"### PR Review Integrity Gate (Anti-Rubber-Stamp): **{report['status']}**",
        "",
        f"- **HEAD Commit**: `{head_display}`",
        f"- **Unresolved Non-Outdated Threads**: `{s['unresolved_active_threads']}` (total threads: `{s['total_threads']}`, unresolved outdated: `{s['unresolved_outdated_threads']}`)",
        f"- **Active Non-Bot `CHANGES_REQUESTED`**: `{s['active_changes_requested']}` (total reviews: `{s['total_reviews']}`)",
        f"- **Unconfirmed Blocking Reviews on HEAD**: `{s['unconfirmed_blocking_head_reviews']}`",
        "",
    ]
    if report["violations"]:
        lines.extend(
            [
                "| Rule | Subject | Finding & Remediation |",
                "| :--- | :--- | :--- |",
            ]
        )
        for v in report["violations"]:
            lines.append(
                f"| `{v['rule']}` | `{v['subject']}` | {v['message']} **Fix:** {v['remediation']} |"
            )
        lines.append("")
    if report["advisories"]:
        lines.append("#### Informational Advisories")
        for adv in report["advisories"]:
            lines.append(f"- {adv}")
        lines.append("")
    return "\n".join(lines)


def _load_inputs(args: argparse.Namespace) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    if args.repo and args.pr is not None:
        return fetch_github_pr_review_data(args.repo, args.pr)

    head_sha = (args.head_sha or "").strip()
    reviews: list[dict[str, Any]] = []
    threads: list[dict[str, Any]] = []

    if args.input:
        payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
        head_sha = head_sha or _extract_head_sha(payload)
        reviews = _extract_list(payload, "reviews")
        threads = _extract_list(payload, "reviewThreads", "review_threads", "threads")

    if args.reviews_file:
        rev_payload = json.loads(Path(args.reviews_file).read_text(encoding="utf-8"))
        head_sha = head_sha or _extract_head_sha(rev_payload)
        reviews = _extract_list(rev_payload, "reviews")

    if args.threads_file:
        th_payload = json.loads(Path(args.threads_file).read_text(encoding="utf-8"))
        head_sha = head_sha or _extract_head_sha(th_payload)
        threads = _extract_list(th_payload, "reviewThreads", "review_threads", "threads")

    return head_sha, reviews, threads


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Abeta-dev Anti-Rubber-Stamp PR Review Integrity Gate."
    )
    parser.add_argument("--repo", help="GitHub repository slug (owner/name) for live gh api query.")
    parser.add_argument("--pr", type=int, help="Pull request number for live gh api query.")
    parser.add_argument("--input", help="Combined JSON file with headRefOid, reviews, and reviewThreads.")
    parser.add_argument("--reviews-file", help="REST/GraphQL PR reviews JSON file.")
    parser.add_argument("--threads-file", help="GraphQL PR reviewThreads JSON file.")
    parser.add_argument("--head-sha", help="Current PR headRefOid (overrides JSON payload).")
    parser.add_argument(
        "--fail-on-outdated",
        action="store_true",
        help="Also fail if unresolved but outdated review threads remain open.",
    )
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args()

    using_live = bool(args.repo or args.pr is not None)
    using_offline = bool(args.input or args.reviews_file or args.threads_file)
    if using_live and (not args.repo or args.pr is None):
        parser.error("--repo and --pr must be provided together.")
    if not using_live and not using_offline:
        parser.error("Provide either --repo + --pr or offline JSON via --input / --reviews-file / --threads-file.")

    head_sha, reviews, threads = _load_inputs(args)
    report = evaluate_pr_review_gate(
        head_sha,
        reviews,
        threads,
        fail_on_outdated=args.fail_on_outdated,
    )

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report))

    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
