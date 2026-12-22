#!/usr/bin/env python3
"""
Extended Security, Concurrency, Reliability & Observability Static Audit Rules
for Abeta-dev/abeta-aidlc (Zero External Dependencies, Linear-Time Scanners).

Derived from real P0/P1 findings caught across Go, React/TypeScript, Push,
Docker, Kubernetes, and OpenTelemetry PRs.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# Go security & SOLID patterns (all linear-time, no nested quantifiers)
GO_RANGE_ATTR_RX = re.compile(r"for\s+_\s*,\s*([A-Za-z_][A-Za-z0-9_]*)\s*:=\s*range\s+[A-Za-z0-9_.]*Attr\b")
GO_MONGO_RAW_ITER_RX = re.compile(r"\.(?:Elements|Values)\s*\(\s*\)")
GO_FILTER_FN_HINT_RX = re.compile(r"(?i)(?:filter|validate|sanitize|cancel|bson|query)")
GO_S3_TRIM_AMZ_META_RX = re.compile(r"""strings\.TrimPrefix\s*\([^,]+,\s*["']x-amz-meta-["']\s*\)""")
GO_IS_LOOPBACK_RX = re.compile(r"\.IsLoopback\s*\(\s*\)")
GO_LOOPBACK_FILE_HINT_RX = re.compile(r"(?i)(?:loopback|host|url|otlp|endpoint|realip|guard|ssrf)")
GO_PRIMITIVE_TYPES = {"int64", "int", "uint64", "string", "bool", "float64"}

# React / TypeScript / Push patterns
TS_REF_CURRENT_ASSIGN_RX = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*Ref)\.current\s*=\s*")
TS_EFFECT_OR_CALLBACK_START_RX = re.compile(
    r"\b(?:useEffect|useLayoutEffect|useInsertionEffect|useCallback|useMemo|useImperativeHandle)\s*\("
)
TS_VALIDATOR_PARSEFLOAT_RX = re.compile(r"\b(?:Number\.)?parseFloat\s*\(")
TS_GET_TOKEN_RX = re.compile(r"\bgetToken\s*\(")
TS_GET_EXISTING_SUB_RX = re.compile(r"\bgetExistingSubscription\s*\(")

# Dockerfile & Kubernetes / OTel patterns
DOCKER_FROM_RX = re.compile(r"^\s*FROM\s+(\S+)", re.I)
DOCKER_USER_RX = re.compile(r"^\s*USER\s+(\S+)", re.I)
DOCKER_WORKDIR_ROOT_RX = re.compile(r"^\s*WORKDIR\s+/root(?:/|\s|$)", re.I)
DOCKER_FLOATING_GO_TAG_RX = re.compile(r"^golang:(\d+\.\d+)(?:-[A-Za-z0-9._-]+)?$", re.I)
INTERNAL_OBS_PORTS = {"8888", "8889", "8890", "9090", "9093", "3100", "3200"}
YAML_PORT_RX = re.compile(r"^\s*-?\s*port\s*:\s*(\d+)\b")
OTEL_PATH_ATTR_KEY_RX = re.compile(r"""^\s*key\s*:\s*["']?(url\.path|http\.target)["']?\s*$""")
OTEL_REGEX_FALSE_RX = re.compile(r"^\s*enabled_regex_matching\s*:\s*false\b", re.I)

# PR title non-descriptive tracking/phase/wave pattern
PR_TITLE_TRACKING_RX = re.compile(
    r"(?i)(?:^|[\s(\[/,:-])(?:"
    r"(?:phase|wave|sprint)[\s_-]?\d+"
    r"|ab[-_]?hr[-_]?\d+"
    r"|(?:gl|rl|ak|up)[-_]\d{2,}"
    r"|(?:jira|eng|lin|pin)[-_]\d+"
    r")(?:$|[\s)\]/,:-])"
)


def _strip_go_comment(line: str) -> str:
    idx = line.find("//")
    return line[:idx] if idx != -1 else line


def _count_go_positional_primitives(sig_line: str) -> tuple[int, str, int]:
    """Parses a single-line Go func parameter list and returns (total_params, top_primitive, top_count)."""
    paren_start = sig_line.find("(")
    if sig_line.startswith("func ("):
        # Skip receiver (...)
        recv_end = sig_line.find(")", paren_start + 1)
        if recv_end == -1:
            return 0, "", 0
        paren_start = sig_line.find("(", recv_end + 1)
    if paren_start == -1:
        return 0, "", 0
    # Find matching closing paren
    depth = 0
    paren_end = -1
    for i in range(paren_start, len(sig_line)):
        ch = sig_line[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                paren_end = i
                break
    if paren_end == -1:
        return 0, "", 0
    inner = sig_line[paren_start + 1 : paren_end].strip()
    if not inner:
        return 0, "", 0

    # Split top-level commas (ignore nested func(...) or map[...])
    parts: list[str] = []
    cur: list[str] = []
    nested = 0
    for ch in inner:
        if ch in "([":
            nested += 1
            cur.append(ch)
        elif ch in ")]":
            nested = max(0, nested - 1)
            cur.append(ch)
        elif ch == "," and nested == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if cur:
        parts.append("".join(cur).strip())

    # Resolve Go grouped parameter types right-to-left: (a, b, c int64) -> 3 x int64
    types_resolved: list[str] = []
    last_type = ""
    for part in reversed(parts):
        tokens = part.split()
        if len(tokens) >= 2:
            last_type = " ".join(tokens[1:])
            types_resolved.append(last_type)
        elif len(tokens) == 1 and last_type:
            types_resolved.append(last_type)
        elif len(tokens) == 1:
            types_resolved.append(tokens[0])

    prim_counts: dict[str, int] = {}
    for t in types_resolved:
        if t in GO_PRIMITIVE_TYPES:
            prim_counts[t] = prim_counts.get(t, 0) + 1
    if not prim_counts:
        return len(types_resolved), "", 0
    top_type, top_count = max(prim_counts.items(), key=lambda kv: kv[1])
    return len(types_resolved), top_type, top_count


def audit_go_security_rules(
    rel: str,
    lines: list[str],
    func_ranges: list[tuple[str, int, int]],
    finding_cls: type[Any],
) -> list[Any]:
    findings: list[Any] = []
    line_to_func: dict[int, tuple[str, int, int]] = {}
    for fn_info in func_ranges:
        fn_name, start, end = fn_info
        for ln in range(start, end + 1):
            line_to_func[ln] = fn_info

        # Rule: excessive positional primitives (silent swap hazard)
        sig_lines = []
        for ln in range(start - 1, min(end, start + 5)):
            sig_lines.append(_strip_go_comment(lines[ln]).strip())
            if "{" in lines[ln]:
                break
        sig = " ".join(sig_lines)
        total_p, top_type, top_count = _count_go_positional_primitives(sig)
        if total_p >= 6 and top_count >= 4:
            findings.append(
                finding_cls(
                    severity="MEDIUM",
                    category="SOLID",
                    rule="go-excessive-positional-primitives",
                    path=rel,
                    line=start,
                    message=(
                        f"Function `{fn_name}` takes {total_p} positional parameters including "
                        f"{top_count} `{top_type}` arguments (high silent parameter-swap hazard)."
                    ),
                    remediation="Group related primitive parameters into a named stack-allocated input struct.",
                )
            )

        fn_body = "\n".join(_strip_go_comment(l) for l in lines[start - 1 : end])

        # Rule: XML namespace-qualified attribute scalar overwrite bypass
        for offset, raw_line in enumerate(lines[start - 1 : end], start=start):
            code = _strip_go_comment(raw_line)
            m = GO_RANGE_ATTR_RX.search(code)
            if m:
                var = m.group(1)
                loop_window = "\n".join(_strip_go_comment(l) for l in lines[offset - 1 : min(end, offset + 25)])
                assigns_scalar = bool(re.search(rf"=\s*{re.escape(var)}\.Value\b", loop_window))
                if assigns_scalar and f"{var}.Name.Local" in loop_window and f"{var}.Name.Space" not in loop_window:
                    findings.append(
                        finding_cls(
                            severity="BLOCKING",
                            category="SECURITY",
                            rule="go-xml-attr-scalar-overwrite",
                            path=rel,
                            line=offset,
                            message=(
                                f"XML attribute loop keys solely on `{var}.Name.Local` without checking "
                                f"`{var}.Name.Space != \"\"` (allows namespaced duplicate attributes to overwrite earlier values)."
                            ),
                            remediation=(
                                f"Reject unexpected namespaces (`if {var}.Name.Space != \"\"`) and fail closed on duplicate attributes."
                            ),
                        )
                    )
                    break

        # Rule: Mongo raw BSON .Elements()/.Values() in filter validators without .Validate()
        if GO_FILTER_FN_HINT_RX.search(fn_name) and ("bson" in fn_body.lower()):
            for offset, raw_line in enumerate(lines[start - 1 : end], start=start):
                code = _strip_go_comment(raw_line)
                if GO_MONGO_RAW_ITER_RX.search(code):
                    if ".Validate()" not in fn_body and "validatedDocElements" not in fn_body and "validatedArrayValues" not in fn_body:
                        findings.append(
                            finding_cls(
                                severity="HIGH",
                                category="SECURITY",
                                rule="go-mongo-raw-bson-without-validate",
                                path=rel,
                                line=offset,
                                message=(
                                    "Raw BSON `.Elements()`/`.Values()` iterated in filter validation without `.Validate()` "
                                    "(misses unterminated NUL bytes, trailing payload smuggling, and forged array keys)."
                                ),
                                remediation="Validate exact declared length and call `.Validate()` on every `bson.Raw` / `bson.RawArray` before iterating.",
                            )
                        )
                        break

        # Rule: S3 double x-amz-meta- prefix stripping on UserMetadata
        if "UserMetadata" in fn_body:
            for offset, raw_line in enumerate(lines[start - 1 : end], start=start):
                code = _strip_go_comment(raw_line)
                if GO_S3_TRIM_AMZ_META_RX.search(code):
                    findings.append(
                        finding_cls(
                            severity="HIGH",
                            category="SECURITY",
                            rule="go-s3-double-trim-amz-meta",
                            path=rel,
                            line=offset,
                            message=(
                                "Stripping `x-amz-meta-` from `UserMetadata` performs double-prefix stripping "
                                "(S3 SDKs already strip one wire prefix, enabling `X-Amz-Meta-X-Amz-Meta-*` smuggling/overwrite)."
                            ),
                            remediation="Do not strip `x-amz-meta-` a second time; validate keys directly with an allowlist/blocklist.",
                        )
                    )
                    break

        # Rule: netip.Addr.IsLoopback() without Zone() == "" check on host/URL validators
        if GO_LOOPBACK_FILE_HINT_RX.search(rel) or GO_LOOPBACK_FILE_HINT_RX.search(fn_name):
            for offset, raw_line in enumerate(lines[start - 1 : end], start=start):
                code = _strip_go_comment(raw_line)
                if GO_IS_LOOPBACK_RX.search(code):
                    if ".Zone()" not in fn_body and ".WithZone(" not in fn_body:
                        findings.append(
                            finding_cls(
                                severity="MEDIUM",
                                category="SECURITY",
                                rule="go-netip-isloopback-zone-check",
                                path=rel,
                                line=offset,
                                message=(
                                    "`.IsLoopback()` checked without verifying `.Zone() == \"\"` "
                                    "(zoned IPv6 literals like `[::1%25eth0]` can bypass strict host checks)."
                                ),
                                remediation="Require `addr.Zone() == \"\"` alongside `addr.Unmap().IsLoopback()`.",
                            )
                        )
                        break

    return findings


def audit_react_ts_security_rules(
    rel: str,
    lines: list[str],
    finding_cls: type[Any],
) -> list[Any]:
    findings: list[Any] = []
    lower_rel = rel.lower()

    # Rule: parseFloat in validator modules accepts trailing garbage like "123abc"
    if "validator" in lower_rel:
        for idx, line in enumerate(lines, start=1):
            code = _strip_go_comment(line)
            if TS_VALIDATOR_PARSEFLOAT_RX.search(code):
                findings.append(
                    finding_cls(
                        severity="MEDIUM",
                        category="CORRECTNESS",
                        rule="ts-parsefloat-validator-trailing-garbage",
                        path=rel,
                        line=idx,
                        message="`parseFloat` inside a validator silently accepts trailing garbage (e.g. `\"123abc\"`, `\"10px\"`).",
                        remediation="Trim the string and parse strictly via `Number(trimmed)` with `Number.isFinite` and non-empty checks.",
                    )
                )

    # Rule: FCM getExistingSubscription calling getToken without pushManager.getSubscription check
    full_text = "\n".join(_strip_go_comment(l) for l in lines)
    if TS_GET_EXISTING_SUB_RX.search(full_text) and TS_GET_TOKEN_RX.search(full_text):
        for idx, line in enumerate(lines, start=1):
            if TS_GET_EXISTING_SUB_RX.search(_strip_go_comment(line)):
                window = "\n".join(_strip_go_comment(l) for l in lines[idx - 1 : min(len(lines), idx + 45)])
                if TS_GET_TOKEN_RX.search(window) and "getSubscription" not in window:
                    findings.append(
                        finding_cls(
                            severity="HIGH",
                            category="SECURITY",
                            rule="push-fcm-gettoken-without-subscription-check",
                            path=rel,
                            line=idx,
                            message=(
                                "`getExistingSubscription()` calls `getToken(...)` without verifying "
                                "`pushManager.getSubscription()` first (silently re-subscribes opted-out/logged-out users)."
                            ),
                            remediation="Verify `Notification.permission === 'granted'` and an active `registration.pushManager.getSubscription()` before calling `getToken`.",
                        )
                    )
                break

    # Rule: React 19 concurrent render violation — top-level `<x>Ref.current = ...` inside component/hook render body
    if rel.endswith(".tsx") or "/hooks/" in rel or "/context/" in rel:
        # Track brace depth inside React components / custom hooks and nested effects/callbacks
        in_component = False
        comp_depth = 0
        nested_callback_depth: int | None = None
        for idx, line in enumerate(lines, start=1):
            code = _strip_go_comment(line)
            if not in_component:
                if re.match(
                    r"^\s*(?:export\s+(?:default\s+)?)?function\s+(?:use[A-Z][A-Za-z0-9_]*|[A-Z][A-Za-z0-9_]*)\s*(?:<[^>]+>)?\(",
                    code,
                ):
                    in_component = True
                    comp_depth = code.count("{") - code.count("}")
                    nested_callback_depth = None
                    continue
            else:
                if nested_callback_depth is None and (
                    TS_EFFECT_OR_CALLBACK_START_RX.search(code)
                    or "=>" in code
                    or re.search(r"\bfunction\s+[A-Za-z_]", code)
                ):
                    if "{" in code:
                        nested_callback_depth = comp_depth + 1
                m_ref = TS_REF_CURRENT_ASSIGN_RX.match(code)
                if m_ref and nested_callback_depth is None and comp_depth == 1:
                    ref_name = m_ref.group(1)
                    findings.append(
                        finding_cls(
                            severity="HIGH",
                            category="CONCURRENCY",
                            rule="react-no-render-ref-mutation",
                            path=rel,
                            line=idx,
                            message=(
                                f"Direct `{ref_name}.current = ...` mutation during render violates React 19 "
                                "concurrent rendering and React Compiler rules."
                            ),
                            remediation=f"Synchronize `{ref_name}.current` inside `useLayoutEffect` or `useEffect` instead of the render body.",
                        )
                    )
                comp_depth += code.count("{") - code.count("}")
                if nested_callback_depth is not None and comp_depth < nested_callback_depth:
                    nested_callback_depth = None
                if comp_depth <= 0:
                    in_component = False
                    comp_depth = 0
                    nested_callback_depth = None

    return findings


def is_dockerfile_path(rel: str) -> bool:
    name = Path(rel).name
    return name == "Dockerfile" or name.startswith("Dockerfile.") or name.endswith(".Dockerfile")


def audit_dockerfile_patterns(rel: str, lines: list[str], finding_cls: type[Any]) -> list[Any]:
    findings: list[Any] = []
    stages: list[tuple[int, str, list[tuple[int, str]]]] = []
    cur_stage: tuple[int, str, list[tuple[int, str]]] | None = None

    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        m_from = DOCKER_FROM_RX.match(stripped)
        if m_from:
            image = m_from.group(1)
            cur_stage = (idx, image, [])
            stages.append(cur_stage)
            if DOCKER_FLOATING_GO_TAG_RX.match(image):
                findings.append(
                    finding_cls(
                        severity="MEDIUM",
                        category="SECURITY",
                        rule="dockerfile-pin-patch-tag",
                        path=rel,
                        line=idx,
                        message=f"Floating Go minor builder tag `{image}` lacks a pinned patch version.",
                        remediation="Pin the exact patch release (e.g., `golang:1.26.0-alpine3.23`) for reproducible builds.",
                    )
                )
        elif cur_stage is not None:
            cur_stage[2].append((idx, stripped))

    if stages:
        final_from_line, final_image, stage_lines = stages[-1]
        is_distroless_nonroot = ":nonroot" in final_image.lower()
        last_user = "nonroot" if is_distroless_nonroot else ""
        last_user_line = final_from_line
        for ln, stmt in stage_lines:
            m_u = DOCKER_USER_RX.match(stmt)
            if m_u:
                last_user = m_u.group(1).strip().lower()
                last_user_line = ln
            if DOCKER_WORKDIR_ROOT_RX.match(stmt) and (not last_user or last_user in {"root", "0", "0:0"}):
                findings.append(
                    finding_cls(
                        severity="HIGH",
                        category="SECURITY",
                        rule="dockerfile-require-non-root-user",
                        path=rel,
                        line=ln,
                        message="Final Dockerfile stage uses `WORKDIR /root` without switching to a non-root `USER`.",
                        remediation="Create a dedicated non-root user, use `/app`, and add `USER app` before `ENTRYPOINT`/`CMD`.",
                    )
                )
        if not last_user or last_user in {"root", "0", "0:0"}:
            findings.append(
                finding_cls(
                    severity="HIGH",
                    category="SECURITY",
                    rule="dockerfile-require-non-root-user",
                    path=rel,
                    line=last_user_line,
                    message="Final Dockerfile stage runs as `root` (missing non-root `USER` directive).",
                    remediation="Add a non-root user (`adduser -S ...` / `USER nonroot`) in the final runtime stage.",
                )
            )
    return findings


def audit_observability_security_rules(
    rel: str,
    lines: list[str],
    finding_cls: type[Any],
) -> list[Any]:
    findings: list[Any] = []
    text = "\n".join(lines)

    # Rule 1: K8s NetworkPolicy wildcard namespaceSelector: {} exposing internal telemetry/backend ports
    if "kind: NetworkPolicy" in text:
        for idx, line in enumerate(lines, start=1):
            if "namespaceSelector: {}" in line:
                # Inspect the enclosing ingress rule block up to the next `- from:` or `egress:` or document sep
                block_end = min(len(lines), idx + 35)
                for j in range(idx, block_end):
                    s = lines[j].strip()
                    if s.startswith(("- from:", "egress:", "---", "kind:")):
                        block_end = j
                        break
                    m_port = YAML_PORT_RX.match(lines[j])
                    if m_port and m_port.group(1) in INTERNAL_OBS_PORTS:
                        findings.append(
                            finding_cls(
                                severity="HIGH",
                                category="SECURITY",
                                rule="k8s-netpol-wildcard-internal-ports",
                                path=rel,
                                line=j + 1,
                                message=(
                                    f"NetworkPolicy exposes internal observability port `{m_port.group(1)}` to wildcard `namespaceSelector: {{}}`."
                                ),
                                remediation="Scope internal telemetry/backend ports strictly to explicit observability namespace labels; expose only UI/OTLP ingress ports (`3000`/`4317`/`4318`) cluster-wide.",
                            )
                        )
                        break

    # Rule 2: OTel Collector deprecated service.telemetry.metrics.address (deprecated >= v0.111.0)
    if "telemetry:" in text and "metrics:" in text and ("otel" in rel.lower() or "receivers:" in text):
        in_telemetry = False
        in_metrics = False
        tel_indent = -1
        met_indent = -1
        for idx, raw in enumerate(lines, start=1):
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            if stripped == "telemetry:":
                in_telemetry = True
                in_metrics = False
                tel_indent = indent
                continue
            if in_telemetry and indent <= tel_indent:
                in_telemetry = False
                in_metrics = False
            if in_telemetry and stripped == "metrics:":
                in_metrics = True
                met_indent = indent
                continue
            if in_metrics and indent <= met_indent:
                in_metrics = False
            if in_metrics and stripped.startswith("address:"):
                val = stripped.split(":", 1)[1].split("#", 1)[0].strip().lower()
                if val and val not in {"null", "~", '""', "''"}:
                    findings.append(
                        finding_cls(
                            severity="HIGH",
                            category="OBSERVABILITY",
                            rule="otel-deprecated-telemetry-address",
                            path=rel,
                            line=idx,
                            message=(
                                f"Deprecated `service.telemetry.metrics.address: {val}` used in OTel Collector config "
                                "(deprecated in v0.111.0 and removed in newer collectors)."
                            ),
                            remediation="Migrate to `service.telemetry.metrics.readers` (`pull.exporter.prometheus`); in Helm values also set `address: null`.",
                        )
                    )

    # Rule 3: OTel tail_sampling string_attribute exact-match on url.path / http.target
    if "tail_sampling" in text or "string_attribute:" in text:
        for idx, raw in enumerate(lines, start=1):
            m_key = OTEL_PATH_ATTR_KEY_RX.match(raw)
            if m_key:
                attr_key = m_key.group(1)
                window_lines = lines[idx : min(len(lines), idx + 8)]
                for offset, wline in enumerate(window_lines, start=idx + 1):
                    if OTEL_REGEX_FALSE_RX.match(wline):
                        findings.append(
                            finding_cls(
                                severity="HIGH",
                                category="CORRECTNESS",
                                rule="otel-tail-sampling-exact-path-match",
                                path=rel,
                                line=offset,
                                message=(
                                    f"Tail-sampling `string_attribute` on `{attr_key}` sets `enabled_regex_matching: false`, "
                                    "silently dropping sub-paths and query strings from 100% critical-route retention."
                                ),
                                remediation="Use anchored RE2 prefix patterns with `enabled_regex_matching: true` and a bounded `cache_max_size`.",
                            )
                        )
                        break

    return findings


def audit_pr_title(pr_title: str, finding_cls: type[Any]) -> list[Any]:
    if not pr_title or not pr_title.strip():
        return []
    m = PR_TITLE_TRACKING_RX.search(pr_title)
    if not m:
        return []
    return [
        finding_cls(
            severity="HIGH",
            category="NAMING",
            rule="naming-no-tracking-prefix-pr-title",
            path="PR_TITLE",
            line=1,
            message=(
                f"PR title contains non-descriptive tracking/phase/wave token `{m.group(0).strip()}`."
            ),
            remediation="Describe the actual behavioral/architectural change in the PR title without phase, wave, sprint, or internal ticket labels.",
        )
    ]
