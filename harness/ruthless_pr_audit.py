#!/usr/bin/env python3
"""
Abeta-dev Ruthless PR Review Static Audit Harness (Zero External Dependencies).

Deterministically enforces Clean Code, SOLID, DRY (zero code repetition),
high cohesion, low footprint, and high-performance invariants across Go,
TypeScript/React, Kotlin/KMP, and Prometheus/Observability repositories.

Designed to run locally, in AI agent review loops (including self-PRs with zero
leniency), and inside GitHub Actions on public repositories.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

SEVERITY_RANK = {"BLOCKING": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}

CODE_EXTENSIONS = {".go", ".ts", ".tsx", ".kt", ".kts", ".yml", ".yaml"}
TEST_MARKERS = ("_test.go", ".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx", ".stories.tsx")
IGNORED_PATH_PARTS = (
    ".git",
    "node_modules",
    "dist",
    "build",
    "storybook-static",
    "coverage",
    "graphify-out",
    "vendor",
    "__tests__",
    "commonTest",
    "jvmTest",
    "androidHostTest",
    "iosTest",
    "wasmJsTest",
)

LOCAL_PATH_RX = re.compile(
    r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|C:[\\/]Users[\\/]|~/Documents|~/Downloads)"
)
SECRET_RX = re.compile(
    r"(BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|npm_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})"
)
GO_FUNC_RX = re.compile(r"^func\s+(?:\([^)]+\)\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]+\])?\(")
KT_FUNC_RX = re.compile(r"^\s*(?:(?:public|private|internal|override|suspend|inline)\s+)*fun\s+(?:<[^>]+>\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\(")
TS_FUNC_RX = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^>]+>)?\(")
UUID_OMITEMPTY_RX = re.compile(r"\buuid\.UUID\b.*`[^`]*json:\"[^\"]*omitempty[^\"]*\"`")
GO_SORT_SLICE_RX = re.compile(r"\bsort\.Slice\s*\(")
GO_REPLACER_RX = re.compile(r"\bstrings\.NewReplacer\s*\(")
GO_REGEXP_COMPILE_RX = re.compile(r"\bregexp\.MustCompile\s*\(")
GO_READ_MEMSTATS_RX = re.compile(r"\bruntime\.ReadMemStats\s*\(")
TS_OMNIBUS_IMPORT_RX = re.compile(r"""from\s+['"]@abeta\.dev/react-libs(?:/[^'"]*)?['"]""")
TS_OBJECT_ENTRIES_EQ_RX = re.compile(r"for\s*\(\s*const\s*\[\s*(\w+)\s*,[^\]]*\]\s+of\s+Object\.entries\(")
KT_RUN_BLOCKING_RX = re.compile(r"\brunBlocking\s*[({]")
KT_CATCH_ALL_RX = re.compile(r"\bcatch\s*\(\s*\w+\s*:\s*(?:Exception|Throwable)\s*\)")
PROM_DIV_NO_CLAMP_RX = re.compile(r"pgxpool_acquired_conns\s*/\s*pgxpool_max_conns\b")
SERVERLESS_ALERT_RX = re.compile(r"alert:\s*ServerlessDBPool\w+")


@dataclass(frozen=True)
class Finding:
    severity: str
    category: str
    rule: str
    path: str
    line: int
    message: str
    remediation: str


def is_ignored_path(rel_path: str) -> bool:
    parts = Path(rel_path).parts
    if any(p in IGNORED_PATH_PARTS for p in parts):
        return True
    lower = rel_path.lower()
    return any(lower.endswith(m.lower()) for m in TEST_MARKERS)


def normalize_code_line(line: str) -> str:
    stripped = re.sub(r"//.*$", "", line).strip()
    if not stripped or stripped in {"{", "}", ");", "),", "return", "return nil", "return err"}:
        return ""
    return re.sub(r"\s+", " ", stripped)


def detect_stack(path: str) -> str:
    ext = Path(path).suffix.lower()
    if ext == ".go":
        return "go"
    if ext in {".ts", ".tsx"}:
        return "react-ts"
    if ext in {".kt", ".kts"}:
        return "kotlin-kmp"
    if ext in {".yml", ".yaml"}:
        return "observability"
    return "generic"


def find_block_functions(lines: list[str], func_rx: re.Pattern[str]) -> list[tuple[str, int, int]]:
    """Returns (name, start_line_1based, end_line_1based) for brace-delimited functions."""
    results: list[tuple[str, int, int]] = []
    i = 0
    n = len(lines)
    while i < n:
        m = func_rx.match(lines[i])
        if not m:
            i += 1
            continue
        name = m.group(1)
        start = i + 1
        depth = 0
        seen_brace = False
        j = i
        while j < n:
            for ch in lines[j]:
                if ch == "{":
                    depth += 1
                    seen_brace = True
                elif ch == "}":
                    depth -= 1
            if seen_brace and depth <= 0:
                results.append((name, start, j + 1))
                break
            j += 1
        i = j + 1 if seen_brace else i + 1
    return results


def audit_file_cohesion(rel: str, lines: list[str], stack: str) -> list[Finding]:
    findings: list[Finding] = []
    max_file_loc = 750
    if len(lines) > max_file_loc and stack in {"go", "react-ts", "kotlin-kmp"}:
        findings.append(
            Finding(
                severity="MEDIUM",
                category="COHESION",
                rule="max-file-loc",
                path=rel,
                line=max_file_loc + 1,
                message=f"Production file has {len(lines)} lines (threshold: {max_file_loc}), reducing cohesion.",
                remediation="Split into smaller, single-responsibility cohesive files aligned to package boundaries.",
            )
        )

    func_rx_map = {"go": GO_FUNC_RX, "kotlin-kmp": KT_FUNC_RX, "react-ts": TS_FUNC_RX}
    func_rx = func_rx_map.get(stack)
    if func_rx:
        max_fn_loc = 110 if rel.endswith(".tsx") else 80
        for name, start, end in find_block_functions(lines, func_rx):
            length = end - start + 1
            if length > max_fn_loc:
                findings.append(
                    Finding(
                        severity="MEDIUM",
                        category="COHESION",
                        rule="max-function-loc",
                        path=rel,
                        line=start,
                        message=f"Function `{name}` spans {length} lines (threshold: {max_fn_loc}).",
                        remediation="Extract cohesive private helpers so each function owns one clear responsibility (SRP).",
                    )
                )
    return findings


def audit_go_patterns(rel: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    func_ranges = find_block_functions(lines, GO_FUNC_RX)
    in_func_lines: set[int] = set()
    for _, start, end in func_ranges:
        in_func_lines.update(range(start, end + 1))

    for idx, line in enumerate(lines, start=1):
        code = re.sub(r"//.*$", "", line)
        if UUID_OMITEMPTY_RX.search(code):
            findings.append(
                Finding(
                    severity="HIGH",
                    category="CORRECTNESS",
                    rule="go-uuid-omitzero",
                    path=rel,
                    line=idx,
                    message="`uuid.UUID` uses `json:\",omitempty\"`, which never omits zero `[16]byte` arrays in Go.",
                    remediation="Replace `omitempty` with Go 1.24+ `omitzero` on `uuid.UUID` struct fields.",
                )
            )
        if idx in in_func_lines and GO_REPLACER_RX.search(code):
            findings.append(
                Finding(
                    severity="HIGH",
                    category="PERFORMANCE",
                    rule="go-hoist-replacer",
                    path=rel,
                    line=idx,
                    message="`strings.NewReplacer(...)` allocated inside a function body on every invocation.",
                    remediation="Hoist read-only `strings.Replacer` to a package-level var for zero per-call allocations.",
                )
            )
        if idx in in_func_lines and GO_REGEXP_COMPILE_RX.search(code):
            findings.append(
                Finding(
                    severity="HIGH",
                    category="PERFORMANCE",
                    rule="go-hoist-regexp",
                    path=rel,
                    line=idx,
                    message="`regexp.MustCompile(...)` called inside a function body.",
                    remediation="Hoist compiled `*regexp.Regexp` to a package-level var.",
                )
            )
        if idx in in_func_lines and GO_READ_MEMSTATS_RX.search(code):
            findings.append(
                Finding(
                    severity="HIGH",
                    category="PERFORMANCE",
                    rule="go-no-stw-readmemstats",
                    path=rel,
                    line=idx,
                    message="`runtime.ReadMemStats` triggers a Stop-The-World pause on the scrape/request path.",
                    remediation="Use lock-free `runtime/metrics` (`/memory/classes/heap/objects:bytes`) instead.",
                )
            )
        if GO_SORT_SLICE_RX.search(code):
            findings.append(
                Finding(
                    severity="LOW",
                    category="PERFORMANCE",
                    rule="go-prefer-slices-sortfunc",
                    path=rel,
                    line=idx,
                    message="Legacy `sort.Slice` uses reflection; Go 1.21+ `slices.SortFunc` is faster and type-safe.",
                    remediation="Replace `sort.Slice` with `slices.SortFunc` and `cmp.Compare`.",
                )
            )
    return findings


def audit_react_ts_patterns(rel: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    if rel.startswith("packages/"):
        for idx, line in enumerate(lines, start=1):
            if TS_OMNIBUS_IMPORT_RX.search(line):
                findings.append(
                    Finding(
                        severity="BLOCKING",
                        category="FOOTPRINT",
                        rule="react-no-omnibus-import",
                        path=rel,
                        line=idx,
                        message="Scoped package imports deprecated omnibus `@abeta.dev/react-libs`.",
                        remediation="Import the leaf module or scoped `@abeta.dev/*` package directly.",
                    )
                )

    for idx, line in enumerate(lines, start=1):
        m = TS_OBJECT_ENTRIES_EQ_RX.search(line)
        if m:
            key_var = m.group(1)
            window = "\n".join(lines[idx : min(len(lines), idx + 4)])
            if re.search(rf"\bif\s*\(\s*{re.escape(key_var)}\s*===", window):
                findings.append(
                    Finding(
                        severity="MEDIUM",
                        category="PERFORMANCE",
                        rule="ts-o1-own-property-lookup",
                        path=rel,
                        line=idx,
                        message="O(N) `Object.entries` linear scan used for single-key equality lookup.",
                        remediation="Use O(1) prototype-safe `Object.getOwnPropertyDescriptor(obj, key)`.",
                    )
                )
    return findings


def audit_kotlin_kmp_patterns(rel: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for idx, line in enumerate(lines, start=1):
        code = re.sub(r"//.*$", "", line)
        if KT_RUN_BLOCKING_RX.search(code):
            findings.append(
                Finding(
                    severity="HIGH",
                    category="PERFORMANCE",
                    rule="kmp-no-runblocking",
                    path=rel,
                    line=idx,
                    message="`runBlocking` in production KMP code risks main-thread ANRs and breaks Wasm/JS.",
                    remediation="Use structured `suspend` functions or scoped `CoroutineScope`.",
                )
            )
        if KT_CATCH_ALL_RX.search(code):
            window = "\n".join(lines[idx - 1 : min(len(lines), idx + 6)])
            if "CancellationException" not in window:
                findings.append(
                    Finding(
                        severity="HIGH",
                        category="CORRECTNESS",
                        rule="kmp-rethrow-cancellation",
                        path=rel,
                        line=idx,
                        message="Broad `catch (Exception|Throwable)` without explicit `CancellationException` rethrow.",
                        remediation="Add `if (e is CancellationException) throw e` at the top of the catch block.",
                    )
                )
    return findings


def audit_observability_patterns(rel: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    text = "\n".join(lines)
    if "groups:" not in text or "rules:" not in text:
        return findings
    for idx, line in enumerate(lines, start=1):
        if PROM_DIV_NO_CLAMP_RX.search(line):
            findings.append(
                Finding(
                    severity="HIGH",
                    category="CORRECTNESS",
                    rule="promql-clamp-min-divisor",
                    path=rel,
                    line=idx,
                    message="Division by `pgxpool_max_conns` without `clamp_min(pgxpool_max_conns, 1)`.",
                    remediation="Guard denominator with `clamp_min(pgxpool_max_conns, 1)` to avoid NaN/Inf on zero pools.",
                )
            )
        if SERVERLESS_ALERT_RX.search(line):
            window = "\n".join(lines[idx - 1 : min(len(lines), idx + 6)])
            if "pgxpool_max_conns <= 10" not in window:
                findings.append(
                    Finding(
                        severity="HIGH",
                        category="CORRECTNESS",
                        rule="promql-serverless-pool-scope",
                        path=rel,
                        line=idx,
                        message="Serverless DB pool alert is missing `pgxpool_max_conns <= 10` scope guard.",
                        remediation="Add `and pgxpool_max_conns <= 10` so traditional large pools do not false-page.",
                    )
                )
    return findings


def audit_dry_clones(file_lines: dict[str, list[str]], window_size: int = 10) -> list[Finding]:
    """Detects normalized multi-line duplicated blocks (>= window_size meaningful lines) across files."""
    findings: list[Finding] = []
    seen: dict[str, tuple[str, int]] = {}
    reported_pairs: set[tuple[str, str]] = set()

    for rel in sorted(file_lines):
        if detect_stack(rel) not in {"go", "react-ts", "kotlin-kmp"}:
            continue
        meaningful: list[tuple[int, str]] = []
        for idx, raw in enumerate(file_lines[rel], start=1):
            norm = normalize_code_line(raw)
            if norm and not norm.startswith(("import ", "package ", "//", "*", "/*", "export type", "export interface")):
                meaningful.append((idx, norm))

        if len(meaningful) < window_size:
            continue

        for pos in range(0, len(meaningful) - window_size + 1):
            chunk = "\n".join(item[1] for item in meaningful[pos : pos + window_size])
            if len(chunk) < 220:
                continue
            digest = hashlib.sha256(chunk.encode("utf-8")).hexdigest()[:16]
            line_no = meaningful[pos][0]
            if digest in seen:
                orig_rel, orig_line = seen[digest]
                if orig_rel != rel or abs(orig_line - line_no) >= window_size:
                    pair = (min(orig_rel, rel), max(orig_rel, rel))
                    if pair not in reported_pairs:
                        reported_pairs.add(pair)
                        findings.append(
                            Finding(
                                severity="HIGH",
                                category="DRY",
                                rule="duplicate-code-block",
                                path=rel,
                                line=line_no,
                                message=(
                                    f"Duplicated {window_size}+ line logic block matches `{orig_rel}:{orig_line}`."
                                ),
                                remediation="Extract shared single-source-of-truth helper or re-export instead of duplicating logic.",
                            )
                        )
            else:
                seen[digest] = (rel, line_no)
    return findings


def audit_hygiene(rel: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for idx, line in enumerate(lines, start=1):
        if LOCAL_PATH_RX.search(line):
            findings.append(
                Finding(
                    severity="BLOCKING",
                    category="HYGIENE",
                    rule="no-local-machine-paths",
                    path=rel,
                    line=idx,
                    message="Hardcoded machine-specific local filesystem path detected.",
                    remediation="Replace with repository-relative path or environment variable.",
                )
            )
        if SECRET_RX.search(line):
            findings.append(
                Finding(
                    severity="BLOCKING",
                    category="SECURITY",
                    rule="no-raw-secrets",
                    path=rel,
                    line=idx,
                    message="Potential private key or credential token pattern detected.",
                    remediation="Remove secret material immediately and inject via secrets manager.",
                )
            )
    return findings


def discover_files(root: Path, base_ref: str | None, explicit_paths: list[str]) -> list[Path]:
    if explicit_paths:
        return [root / p for p in explicit_paths if (root / p).is_file()]
    if base_ref:
        out = subprocess.check_output(
            ["git", "diff", "--name-only", "--diff-filter=ACMR", f"{base_ref}...HEAD"],
            cwd=root,
            text=True,
        )
        return [root / p.strip() for p in out.splitlines() if p.strip() and (root / p.strip()).is_file()]
    out = subprocess.check_output(["git", "ls-files"], cwd=root, text=True)
    return [root / p.strip() for p in out.splitlines() if p.strip() and (root / p.strip()).is_file()]


def audit_paths(root: Path, paths: Iterable[Path], clone_window: int = 10) -> list[Finding]:
    findings: list[Finding] = []
    file_lines: dict[str, list[str]] = {}

    for p in paths:
        try:
            rel = p.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            rel = p.as_posix()
        if Path(rel).suffix.lower() not in CODE_EXTENSIONS or is_ignored_path(rel):
            continue
        try:
            lines = p.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        file_lines[rel] = lines
        stack = detect_stack(rel)
        findings.extend(audit_hygiene(rel, lines))
        findings.extend(audit_file_cohesion(rel, lines, stack))
        if stack == "go":
            findings.extend(audit_go_patterns(rel, lines))
        elif stack == "react-ts":
            findings.extend(audit_react_ts_patterns(rel, lines))
        elif stack == "kotlin-kmp":
            findings.extend(audit_kotlin_kmp_patterns(rel, lines))
        elif stack == "observability":
            findings.extend(audit_observability_patterns(rel, lines))

    findings.extend(audit_dry_clones(file_lines, window_size=clone_window))
    findings.sort(key=lambda f: (-SEVERITY_RANK.get(f.severity, 0), f.path, f.line, f.rule))
    return findings


def render_markdown(findings: list[Finding], scanned_count: int) -> str:
    if not findings:
        return (
            f"### Ruthless PR Static Audit: PASS\n\n"
            f"- Scanned `{scanned_count}` production file(s): **0** SOLID/DRY/cohesion/footprint/performance/hygiene findings.\n"
        )
    lines = [
        f"### Ruthless PR Static Audit: {len(findings)} Finding(s) across `{scanned_count}` file(s)",
        "",
        "| Severity | Category | Rule | Location | Finding & Remediation |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for f in findings:
        lines.append(
            f"| **{f.severity}** | `{f.category}` | `{f.rule}` | `{f.path}:{f.line}` | {f.message} **Fix:** {f.remediation} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Abeta-dev Ruthless PR Static Audit Harness.")
    parser.add_argument("--root", default=".", help="Repository root directory.")
    parser.add_argument("--base-ref", default=None, help="Git base ref to diff against (e.g. origin/main).")
    parser.add_argument("--paths", nargs="*", default=[], help="Explicit repo-relative file paths to audit.")
    parser.add_argument("--clone-window", type=int, default=10, help="Meaningful lines per DRY clone window.")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument(
        "--fail-on",
        choices=("none", "blocking", "high", "medium", "low"),
        default="blocking",
        help="Minimum severity level that triggers a non-zero exit code.",
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    paths = discover_files(root, args.base_ref, args.paths)
    code_paths = [
        p for p in paths if p.suffix.lower() in CODE_EXTENSIONS and not is_ignored_path(p.relative_to(root).as_posix())
    ]
    findings = audit_paths(root, code_paths, clone_window=args.clone_window)

    if args.format == "json":
        print(
            json.dumps(
                {
                    "scanned_files": len(code_paths),
                    "finding_count": len(findings),
                    "findings": [asdict(f) for f in findings],
                },
                indent=2,
            )
        )
    else:
        print(render_markdown(findings, len(code_paths)))

    if args.fail_on != "none":
        threshold = SEVERITY_RANK[args.fail_on.upper()]
        if any(SEVERITY_RANK.get(f.severity, 0) >= threshold for f in findings):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
