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
import ast
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

try:
    from ruthless_security_rules import (
        audit_dockerfile_patterns,
        audit_go_security_rules,
        audit_observability_security_rules,
        audit_pr_title,
        audit_react_ts_security_rules,
        is_dockerfile_path,
    )
except ImportError:  # pragma: no cover - package import path
    from harness.ruthless_security_rules import (
        audit_dockerfile_patterns,
        audit_go_security_rules,
        audit_observability_security_rules,
        audit_pr_title,
        audit_react_ts_security_rules,
        is_dockerfile_path,
    )

SEVERITY_RANK = {"BLOCKING": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}

CODE_EXTENSIONS = {".go", ".ts", ".tsx", ".kt", ".kts", ".yml", ".yaml"}
NAMING_SYMBOL_EXTENSIONS = {".go", ".ts", ".tsx", ".kt", ".kts", ".py"}
TEST_MARKERS = ("_test.go", ".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx", ".stories.tsx")
BUILD_IGNORED_PARTS = (
    ".git",
    "node_modules",
    "dist",
    "build",
    "storybook-static",
    "coverage",
    "graphify-out",
    "vendor",
)
TEST_IGNORED_PARTS = (
    "__tests__",
    "commonTest",
    "jvmTest",
    "androidHostTest",
    "iosTest",
    "wasmJsTest",
)
IGNORED_PATH_PARTS = BUILD_IGNORED_PARTS + TEST_IGNORED_PARTS

LOCAL_PATH_RX = re.compile(
    r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|C:[\\/]Users[\\/]|~/Documents|~/Downloads)"
)
SECRET_RX = re.compile(
    r"(BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|npm_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})"
)
GO_FUNC_RX = re.compile(r"^func\s+(?:\([^)]+\)\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]+\])?\(")
KT_FUNC_RX = re.compile(
    r"^\s*(?:(?:public|private|internal|protected|override|suspend|inline|operator|infix|open|final|expect|actual)\s+)*"
    r"fun\s+(?:<[^>]+>\s+)?(?:[A-Za-z0-9_<>?.,]+\.)?([A-Za-z_][A-Za-z0-9_]*)\s*\("
)
KT_BACKTICK_FUNC_RX = re.compile(
    r"^\s*(?:(?:public|private|internal|protected|override|suspend|inline|operator|infix|open|final|expect|actual)\s+)*"
    r"fun\s+(?:<[^>]+>\s+)?`([^`]+)`\s*\("
)
TS_FUNC_RX = re.compile(r"^\s*(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^>]+>)?\(")
UUID_OMITEMPTY_RX = re.compile(r"\buuid\.UUID\b.*`[^`]*json:\"[^\"]*omitempty[^\"]*\"`")
GO_SORT_SLICE_RX = re.compile(r"\bsort\.Slice\s*\(")
GO_REPLACER_RX = re.compile(r"\bstrings\.NewReplacer\s*\(")
GO_REGEXP_COMPILE_RX = re.compile(r"\bregexp\.MustCompile\s*\(")
GO_READ_MEMSTATS_RX = re.compile(r"\bruntime\.ReadMemStats\s*\(")
GO_PARSEFLOAT_RX = re.compile(r"\bstrconv\.ParseFloat\s*\(\s*([^,]+),")
GO_PARSEFLOAT_LHS_RX = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*,\s*[A-Za-z_][A-Za-z0-9_]*\s*:?=\s*strconv\.ParseFloat\b")
GO_AMOUNT_RATE_HINT_RX = re.compile(
    r"(?i)(?:amount|rate|rps|price|tax|percent|ratio|limit|threshold|quantity|salary|balance|budget|discount|interest|gross|margin|premium|score|weight|total|\b(?:amt|fee|pct|qty|net|cost|val|value|parsed|raw|q)\b)"
)
GO_CLEAR_DIALTLS_CTX_RX = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.DialTLSContext\s*=\s*nil\b")
TS_OMNIBUS_IMPORT_RX = re.compile(r"""from\s+['"]@abeta\.dev/react-libs(?:/[^'"]*)?['"]""")
TS_OBJECT_ENTRIES_EQ_RX = re.compile(r"for\s*\(\s*const\s*\[\s*(\w+)\s*,[^\]]*\]\s+of\s+Object\.entries\(")
TS_EVENTSOURCE_RX = re.compile(r"\bnew\s+EventSource\s*\(")
TS_AUTH_HEADER_HELPER_RX = re.compile(
    r"""(?:['"]Authorization['"]|\bAuthorization\s*:|\b(?:get|build|create|make|with)AuthHeaders?\b|\bauthHeaders?\b)"""
)
TS_SSE_FETCH_ALT_RX = re.compile(r"\b(?:fetchEventSource|EventSourcePolyfill)\b")
KT_RUN_BLOCKING_RX = re.compile(r"\brunBlocking\s*[({]")
KT_CATCH_ALL_RX = re.compile(r"\bcatch\s*\(\s*\w+\s*:\s*(?:Exception|Throwable)\s*\)")
PROM_DIV_NO_CLAMP_RX = re.compile(r"pgxpool_acquired_conns\s*/\s*pgxpool_max_conns\b")
SERVERLESS_ALERT_RX = re.compile(r"alert:\s*ServerlessDBPool\w+")

# Naming hygiene: forbid tracking/ticket/audit/phase/wave/release-patch prefixes in folders, filenames, and symbols.
FOLDER_TRACKING_PREFIX_RX = re.compile(
    r"(?i)(?:^|[-_])(?:"
    r"(?:phase|wave)[-_]?\d+"
    r"|ab[-_]?hr[-_]?\d+"
    r"|(?:gl|rl|ak|up)[-_]?\d{2,}"
    r"|(?:jira|eng|lin|pin)[-_]?\d+"
    r"|v0\d{2,}"
    r"|v\d+\.\d+(?:\.\d+)?"
    r")(?:$|[-_])"
)
FILE_TRACKING_PREFIX_RX = re.compile(
    r"(?i)(?:^|[-_.])(?:"
    r"(?:phase|wave)[-_]?\d+"
    r"|ab[-_]?hr[-_]?\d+"
    r"|(?:gl|rl|ak|up)[-_]?\d{2,}"
    r"|(?:jira|eng|lin|pin)[-_]?\d+"
    r"|v0\d{2,}"
    r"|v\d+\.\d+(?:\.\d+)?"
    r")(?:$|[-_.])"
)
SYMBOL_TRACKING_PREFIX_RX = re.compile(
    r"(?:"
    r"(?:^|(?<=[_\-.])|(?<=[a-z])|(?<=[A-Z]))(?:Phase|Wave|PHASE|WAVE)[-_]?\d+(?:$|(?=[_\-.A-Z])|(?=[a-z]))"
    r"|(?:^|(?<=[_\-.]))(?:phase|wave)[-_]?\d+(?:$|(?=[_\-.A-Z]))"
    r"|(?:^|(?<=[_\-.])|(?<=[a-z0-9]))(?:AB|Ab)[-_]?(?:HR|Hr)[-_]?\d+(?:$|(?=[_\-.A-Z]))"
    r"|(?:^|(?<=[_\-.])|(?<=[a-z]))(?:GL|RL|AK|UP|Gl|Rl|Ak|Up)[-_]?\d{2,}(?:$|(?=[_\-.A-Z]))"
    r"|(?:^|(?<=[_\-.])|(?<=[a-z]))(?:JIRA|ENG|LIN|PIN|Jira|Eng|Lin|Pin)[-_]?\d+(?:$|(?=[_\-.A-Z]))"
    r"|(?:^|(?<=[_\-.]))(?:ab[-_]?hr[-_]?\d+|(?:gl|rl|ak|up)[-_]?\d{2,}|(?:jira|eng|lin|pin)[-_]?\d+)(?:$|(?=[_\-.A-Z]))"
    r"|(?:^|(?<=[_\-.])|(?<=[a-zA-Z]))[Vv]0\d{2,}(?:$|(?=[_\-.A-Z]))"
    r")"
)
TEST_TITLE_TRACKING_PREFIX_RX = re.compile(
    r"(?i)(?:^|[\s_\-./(\[:])(?:"
    r"(?:phase|wave)[\s_-]?\d+"
    r"|ab[-_]?hr[-_]?\d+"
    r"|(?:gl|rl|ak|up)[-_]?\d{2,}"
    r"|(?:jira|eng|lin|pin)[-_]\d+"
    r"|(?:jira|eng|lin|pin)\d{2,}"
    r"|v0\d{2,}"
    r"|v0\.\d+(?:\.\d+)?"
    r")(?:$|[\s_\-./)\]:,])"
)
GO_TYPE_RX = re.compile(r"^\s*type\s+([A-Za-z_][A-Za-z0-9_]*)\b")
GO_SUBTEST_RX = re.compile(r"""^\s*t\.Run\s*\(\s*"([^"]+)"\s*,""")
KT_TYPE_RX = re.compile(
    r"^\s*(?:(?:public|private|internal|protected|open|final|abstract|sealed|data|value|enum|inner|annotation|expect|actual|companion)\s+)*"
    r"(?:class|interface|object|typealias)\s+([A-Za-z_][A-Za-z0-9_]*)\b"
)
TS_TYPE_RX = re.compile(
    r"^\s*(?:export\s+)?(?:declare\s+)?(?:abstract\s+)?(?:class|interface|type|enum)\s+([A-Za-z_][A-Za-z0-9_]*)\b"
)
TS_EXPORT_CONST_RX = re.compile(r"^\s*export\s+const\s+([A-Za-z_][A-Za-z0-9_]*)\b")
TS_TEST_CALL_PREFIX_RX = re.compile(
    r"""^\s*(?:describe|it|test)(?:\.(?:only|skip|concurrent|each))?\s*\(\s*(['"`])"""
)


def _extract_ts_test_title(line: str) -> str | None:
    """Linear-time extractor for JS/TS describe/it/test quoted or template-literal titles."""
    m = TS_TEST_CALL_PREFIX_RX.match(line)
    if not m:
        return None
    quote = m.group(1)
    idx = m.end()
    chars: list[str] = []
    escaped = False
    while idx < len(line):
        ch = line[idx]
        if escaped:
            chars.append(ch)
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == quote:
            return "".join(chars)
        else:
            chars.append(ch)
        idx += 1
    return None


@dataclass(frozen=True)
class Finding:
    severity: str
    category: str
    rule: str
    path: str
    line: int
    message: str
    remediation: str


def is_build_ignored_path(rel_path: str) -> bool:
    parts = Path(rel_path).parts
    return any(p in BUILD_IGNORED_PARTS for p in parts)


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
            if not seen_brace and j > i and func_rx.match(lines[j]):
                break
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
        i = j + 1 if seen_brace else (j if j < n and func_rx.match(lines[j]) else i + 1)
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


def _check_go_parsefloat_guard(
    rel: str, idx: int, code: str, lines: list[str], fn_name: str, fn_end: int
) -> Finding | None:
    pf_match = GO_PARSEFLOAT_RX.search(code)
    if not pf_match:
        return None
    arg_expr = pf_match.group(1).strip()
    if arg_expr.startswith(('"', "'")):
        return None
    if not (GO_AMOUNT_RATE_HINT_RX.search(code) or GO_AMOUNT_RATE_HINT_RX.search(fn_name)):
        return None
    window = "\n".join(re.sub(r"//.*$", "", l) for l in lines[idx - 1 : min(fn_end, idx + 8)])
    has_nan = "math.IsNaN" in window
    has_inf = "math.IsInf" in window
    has_two_sided_bound = False
    lhs_m = GO_PARSEFLOAT_LHS_RX.search(code)
    if lhs_m:
        var_rx = re.escape(lhs_m.group(1))
        has_lower = bool(re.search(rf"\b{var_rx}\s*(?:<=?)\s*[-0-9.]", window))
        has_upper = bool(re.search(rf"\b{var_rx}\s*(?:>=?)\s*[-0-9.]", window))
        has_two_sided_bound = has_lower and has_upper
    if has_nan and (has_inf or has_two_sided_bound):
        return None
    return Finding(
        severity="HIGH",
        category="CORRECTNESS",
        rule="go-parsefloat-nan-inf-guard",
        path=rel,
        line=idx,
        message=(
            "`strconv.ParseFloat` on numeric/amount/rate input accepts `NaN` and `±Inf` "
            "with `err == nil` without explicit `math.IsNaN`/`math.IsInf` guards."
        ),
        remediation=(
            "Guard parsed floats with `if err != nil || math.IsNaN(v) || math.IsInf(v, 0)` "
            "(or parse decimal amounts via exact integer paise)."
        ),
    )


def _check_go_clear_dialtls(
    rel: str, idx: int, code: str, lines: list[str], fn_start: int, fn_end: int
) -> Finding | None:
    dial_m = GO_CLEAR_DIALTLS_CTX_RX.search(code)
    if not dial_m:
        return None
    var_name = dial_m.group(1)
    fn_body = "\n".join(re.sub(r"//.*$", "", l) for l in lines[fn_start - 1 : fn_end])
    if re.search(rf"\b{re.escape(var_name)}\.DialTLS\s*=\s*nil\b", fn_body):
        return None
    return Finding(
        severity="HIGH",
        category="SECURITY",
        rule="go-clear-dialtls-with-dialtlscontext",
        path=rel,
        line=idx,
        message=(
            f"`{var_name}.DialTLSContext = nil` clears the context TLS dialer without "
            f"also clearing legacy `{var_name}.DialTLS = nil`."
        ),
        remediation=(
            f"Set `{var_name}.DialTLS = nil` alongside `{var_name}.DialTLSContext = nil` "
            "so a cloned transport's legacy DialTLS hook cannot bypass safe DialContext / SSRF checks."
        ),
    )


def audit_go_patterns(rel: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    func_ranges = find_block_functions(lines, GO_FUNC_RX)
    in_func_lines: set[int] = set()
    line_to_func: dict[int, tuple[str, int, int]] = {}
    for fn_info in func_ranges:
        _, start, end = fn_info
        for ln in range(start, end + 1):
            in_func_lines.add(ln)
            line_to_func[ln] = fn_info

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
        if idx in in_func_lines:
            fn_name, fn_start, fn_end = line_to_func[idx]
            pf_finding = _check_go_parsefloat_guard(rel, idx, code, lines, fn_name, fn_end)
            if pf_finding is not None:
                findings.append(pf_finding)
            dial_finding = _check_go_clear_dialtls(rel, idx, code, lines, fn_start, fn_end)
            if dial_finding is not None:
                findings.append(dial_finding)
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
    findings.extend(audit_go_security_rules(rel, lines, func_ranges, Finding))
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
        code = re.sub(r"//.*$", "", line)
        m = TS_OBJECT_ENTRIES_EQ_RX.search(code)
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
        if TS_EVENTSOURCE_RX.search(code) and not TS_SSE_FETCH_ALT_RX.search(code):
            nearby = "\n".join(
                re.sub(r"//.*$", "", l)
                for l in lines[max(0, idx - 26) : min(len(lines), idx + 25)]
            )
            if TS_AUTH_HEADER_HELPER_RX.search(nearby) and not TS_SSE_FETCH_ALT_RX.search(nearby):
                findings.append(
                    Finding(
                        severity="HIGH",
                        category="SECURITY",
                        rule="ts-eventsource-auth-header",
                        path=rel,
                        line=idx,
                        message=(
                            "Browser `EventSource` cannot send custom `Authorization` headers; "
                            "pairing `new EventSource(...)` with Authorization header helpers silently drops bearer auth."
                        ),
                        remediation=(
                            "Authenticate SSE with HttpOnly session cookies (`{ withCredentials: true }`) "
                            "or stream via `fetch()` + `ReadableStream` when `Authorization` headers are required."
                        ),
                    )
                )
    findings.extend(audit_react_ts_security_rules(rel, lines, Finding))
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
    findings.extend(audit_observability_security_rules(rel, lines, Finding))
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


# Multi-line import blocks skipped by `audit_dry_clones`, per stack.
# TS: `import {`, `import type {`, `import React, {` (optionally `import type X, {`)
# opening a block whose `from '...'` specifier comes on a later line.
_TS_IMPORT_BLOCK_START = re.compile(r"^import\s+(?:type\s+)?(?:[A-Za-z_$][\w$]*\s*,\s*)?\{")
# A module specifier `from '...'` / `from "..."`. Only the opening quote is
# required: `normalize_code_line` strips `//...`, so `from 'https://cdn/x'`
# normalizes to `from 'https:` and must still close the block.
_TS_IMPORT_FROM = re.compile(r"\bfrom\s*['\"]")


def _import_block_starts(stack: str, norm: str) -> bool:
    if stack == "go":
        return norm.startswith("import (") and ")" not in norm
    if stack == "react-ts":
        return bool(_TS_IMPORT_BLOCK_START.match(norm)) and not _TS_IMPORT_FROM.search(norm)
    return False


def _import_block_ends(stack: str, norm: str) -> bool:
    if stack == "go":
        return norm.startswith(")")
    if stack == "react-ts":
        # Matches `} from './x';`, `}from './x'`, and a bare `from './x'` line
        # (Prettier `semi: false` with `}` on its own line), with or without `;`.
        return bool(_TS_IMPORT_FROM.search(norm))
    return True


def audit_dry_clones(file_lines: dict[str, list[str]], window_size: int = 10) -> list[Finding]:
    """Detects normalized multi-line duplicated blocks (>= window_size meaningful lines) across files."""
    findings: list[Finding] = []
    seen: dict[str, tuple[str, int]] = {}
    reported_pairs: set[tuple[str, str]] = set()

    for rel in sorted(file_lines):
        stack = detect_stack(rel)
        if stack not in {"go", "react-ts", "kotlin-kmp"}:
            continue
        meaningful: list[tuple[int, str]] = []
        in_import_block = False
        for idx, raw in enumerate(file_lines[rel], start=1):
            norm = normalize_code_line(raw)
            # Lines inside a Go `import ( ... )` block or a multi-line TS
            # `import { ... } from '...'` are not logic: identical import lists
            # in sibling packages are not clones. Enter/exit rules are per stack
            # so a Go close condition can never end a TS block (or vice versa).
            if in_import_block:
                if _import_block_ends(stack, norm):
                    in_import_block = False
                continue
            if _import_block_starts(stack, norm):
                in_import_block = True
                continue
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


def audit_path_naming(rel: str) -> list[Finding]:
    """Enforces self-explanatory domain naming for folder segments and filenames."""
    findings: list[Finding] = []
    parts = Path(rel).parts
    for seg in parts[:-1]:
        if seg.startswith("."):
            continue
        m = FOLDER_TRACKING_PREFIX_RX.search(seg) or SYMBOL_TRACKING_PREFIX_RX.search(seg)
        if m:
            findings.append(
                Finding(
                    severity="HIGH",
                    category="NAMING",
                    rule="naming-no-tracking-prefix-folder",
                    path=rel,
                    line=1,
                    message=(
                        f"Folder segment `{seg}` contains non-descriptive tracking/phase/wave/patch token "
                        f"`{m.group(0).strip('_-')}`."
                    ),
                    remediation=(
                        "Rename the directory to a self-explanatory domain package name "
                        "(major API folders like `v1/`, `v2/` remain allowed)."
                    ),
                )
            )

    fname = parts[-1]
    if fname.lower() != "changelog.md":
        base = re.sub(r"\.(?:test|spec|stories)\.[A-Za-z0-9]+$", "", fname)
        base = re.sub(r"\.[A-Za-z0-9]+$", "", base)
        m = FILE_TRACKING_PREFIX_RX.search(base) or SYMBOL_TRACKING_PREFIX_RX.search(base)
        if m:
            findings.append(
                Finding(
                    severity="HIGH",
                    category="NAMING",
                    rule="naming-no-tracking-prefix-file",
                    path=rel,
                    line=1,
                    message=(
                        f"Filename `{fname}` contains non-descriptive tracking/phase/wave/patch token "
                        f"`{m.group(0).strip('_-.')}`."
                    ),
                    remediation=(
                        "Rename the file after the domain capability it owns "
                        "(e.g., `core-utils.test.ts` instead of release/phase/ticket prefixes)."
                    ),
                )
            )
    return findings


def _iter_declared_symbols(rel: str, lines: list[str]) -> list[tuple[int, str, bool]]:
    """Returns (line_1based, name_or_title, is_test_title) for code/test declarations."""
    ext = Path(rel).suffix.lower()
    declared: list[tuple[int, str, bool]] = []
    if ext == ".py":
        try:
            tree = ast.parse("\n".join(lines))
        except SyntaxError:
            return declared
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                declared.append((node.lineno, node.name, False))
        declared.sort(key=lambda item: (item[0], item[1]))
        return declared

    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if stripped.startswith("//"):
            continue
        code = re.sub(r"//.*$", "", line)
        if ext == ".go":
            m = GO_FUNC_RX.match(code) or GO_TYPE_RX.match(code)
            if m:
                declared.append((idx, m.group(1), False))
            sm = GO_SUBTEST_RX.match(line)
            if sm:
                declared.append((idx, sm.group(1), True))
        elif ext in {".kt", ".kts"}:
            bm = KT_BACKTICK_FUNC_RX.match(line)
            if bm:
                declared.append((idx, bm.group(1), True))
            else:
                m = KT_FUNC_RX.match(code) or KT_TYPE_RX.match(code)
                if m:
                    declared.append((idx, m.group(1), False))
        elif ext in {".ts", ".tsx"}:
            m = TS_FUNC_RX.match(code) or TS_TYPE_RX.match(code) or TS_EXPORT_CONST_RX.match(code)
            if m:
                declared.append((idx, m.group(1), False))
            title = _extract_ts_test_title(line)
            if title is not None:
                declared.append((idx, title, True))
    return declared


def audit_symbol_naming(rel: str, lines: list[str]) -> list[Finding]:
    """Enforces self-explanatory naming across method, function, class, type, and test declarations."""
    findings: list[Finding] = []
    for line_no, name, is_test_title in _iter_declared_symbols(rel, lines):
        rx = TEST_TITLE_TRACKING_PREFIX_RX if is_test_title else SYMBOL_TRACKING_PREFIX_RX
        m = rx.search(name)
        if m:
            kind = "Test title" if is_test_title else "Declaration"
            findings.append(
                Finding(
                    severity="HIGH",
                    category="NAMING",
                    rule="naming-no-tracking-prefix-symbol",
                    path=rel,
                    line=line_no,
                    message=(
                        f"{kind} `{name}` contains non-descriptive tracking/issue/phase/wave/patch token "
                        f"`{m.group(0).strip()}`."
                    ),
                    remediation=(
                        "Rename using a clear domain/behavior name without ticket, audit, phase, wave, "
                        "or release-patch identifiers."
                    ),
                )
            )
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


def audit_paths(
    root: Path,
    paths: Iterable[Path],
    clone_window: int = 10,
    *,
    pr_title: str = "",
) -> list[Finding]:
    findings: list[Finding] = []
    if pr_title:
        findings.extend(audit_pr_title(pr_title, Finding))
    file_lines: dict[str, list[str]] = {}

    for p in paths:
        try:
            rel = p.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            rel = p.as_posix()
        if is_build_ignored_path(rel):
            continue

        findings.extend(audit_path_naming(rel))
        ext = Path(rel).suffix.lower()
        lines: list[str] | None = None
        if ext in NAMING_SYMBOL_EXTENSIONS:
            try:
                lines = p.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                lines = None
            if lines is not None:
                findings.extend(audit_symbol_naming(rel, lines))

        if is_dockerfile_path(rel):
            try:
                dlines = p.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            findings.extend(audit_hygiene(rel, dlines))
            findings.extend(audit_dockerfile_patterns(rel, dlines, Finding))
            continue

        if ext not in CODE_EXTENSIONS or is_ignored_path(rel):
            continue
        if lines is None:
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
    parser.add_argument("--pr-title", default="", help="Optional pull request title to audit for naming hygiene.")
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
    audit_targets = []
    for p in paths:
        try:
            rel = p.resolve().relative_to(root).as_posix()
        except ValueError:
            rel = p.as_posix()
        if not is_build_ignored_path(rel):
            audit_targets.append(p)
    findings = audit_paths(root, audit_targets, clone_window=args.clone_window, pr_title=args.pr_title)

    if args.format == "json":
        print(
            json.dumps(
                {
                    "scanned_files": len(audit_targets),
                    "finding_count": len(findings),
                    "findings": [asdict(f) for f in findings],
                },
                indent=2,
            )
        )
    else:
        print(render_markdown(findings, len(audit_targets)))

    if args.fail_on != "none":
        threshold = SEVERITY_RANK[args.fail_on.upper()]
        if any(SEVERITY_RANK.get(f.severity, 0) >= threshold for f in findings):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
