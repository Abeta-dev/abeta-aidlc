#!/usr/bin/env python3
"""
Cross-Repo Wire-Parity Guardrail Harness for Abeta-dev.

Mechanically verifies that canonical cross-repository contracts remain 100%
synchronized across Go (go-libs, go-fintech-india, go-app-kit, sdui-bff,
layout-engine), TypeScript (react-libs), and Kotlin Multiplatform (kmp):
  - push-wire-v1
  - sdui-wire-v1
  - india-tax-kyc-v1
  - impersonation-wire-v1
  - http-envelope-v1

Supports --override-repo <repo_id>=<local_dir> (repeatable) so reusable CI workflows
running on an unmerged PR inside any upstream repo validate that PR's working tree
directly against frozen contracts and live main branches of sibling repos.

Supports --strict-parity (legacy alias: --strict-wave2) to promote extended
cross-repo parity checks from advisory notices into hard failures once target
upstream releases land on main.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_overrides(raw_overrides: list[str], valid_repo_ids: set[str]) -> dict[str, Path]:
    overrides: dict[str, Path] = {}
    for item in raw_overrides:
        if "=" not in item:
            raise ValueError(f"Invalid --override-repo '{item}': expected <repo_id>=<local_dir>")
        repo_id, raw_dir = item.split("=", 1)
        repo_id = repo_id.strip()
        if repo_id not in valid_repo_ids:
            raise ValueError(f"Unknown repo_id '{repo_id}' in --override-repo (expected one of {sorted(valid_repo_ids)})")
        override_dir = Path(raw_dir).resolve()
        if not override_dir.is_dir():
            raise FileNotFoundError(f"Override directory does not exist for '{repo_id}': {override_dir}")
        overrides[repo_id] = override_dir
    return overrides


def fetch_repo_bytes(
    repo_entry: dict[str, Any],
    rel_path: str,
    mode: str,
    overrides: dict[str, Path] | None = None,
) -> bytes:
    rid = repo_entry["id"]
    if overrides and rid in overrides:
        base = overrides[rid]
        candidate = (base / rel_path).resolve()
        if base not in candidate.parents and candidate != base:
            raise ValueError(f"Refusing path outside override directory for {rid}: {rel_path}")
        if not candidate.is_file():
            raise FileNotFoundError(f"Missing overridden file for {rid}: {rel_path}")
        return candidate.read_bytes()

    if mode in ("local", "auto"):
        candidate = (ROOT / repo_entry["local_rel_path"]).resolve() / rel_path
        if candidate.is_file():
            return candidate.read_bytes()
        if mode == "local":
            raise FileNotFoundError(f"Missing local file: {candidate}")
    raw_url = f"https://raw.githubusercontent.com/{repo_entry['repo']}/main/{rel_path}"
    return _fetch_with_retry(raw_url)


# Transient raw.githubusercontent.com failures (for example "503 Backend.max_conn
# reached") failed cross-repo CI gates on unrelated PRs (go-libs Dec 25,
# go-app-kit#103 Dec 28). Retry 5xx, 429 and network errors with backoff; 404 and
# other 4xx responses are real answers and are raised at once.
RETRY_ATTEMPTS = 4
RETRY_BASE_DELAY_SECONDS = 1.0


def _fetch_with_retry(url: str, sleep: Any = time.sleep) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "abeta-aidlc-harness/0.6.11"})
    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if attempt == RETRY_ATTEMPTS or not (exc.code == 429 or exc.code >= 500):
                raise
        except (urllib.error.URLError, TimeoutError, http.client.HTTPException, ConnectionError):
            # URLError covers failures while connecting; a read timeout,
            # dropped connection or truncated body during resp.read() raises
            # TimeoutError, http.client.HTTPException (RemoteDisconnected,
            # IncompleteRead) or ConnectionError instead.
            if attempt == RETRY_ATTEMPTS:
                raise
        sleep(RETRY_BASE_DELAY_SECONDS * (2 ** (attempt - 1)))
    raise AssertionError("unreachable")


def fetch_repo_file(
    repo_entry: dict[str, Any],
    rel_path: str,
    mode: str,
    overrides: dict[str, Path] | None = None,
) -> str:
    return fetch_repo_bytes(repo_entry, rel_path, mode, overrides).decode("utf-8", errors="ignore")


def _has_quoted_token(text: str, token: str, case_insensitive: bool = False) -> bool:
    haystack = text.lower() if case_insensitive else text
    needle = token.lower() if case_insensitive else token
    return f'"{needle}"' in haystack or f"'{needle}'" in haystack


def _cgst_rule_35_inclusive(gross_paise: int, rate_bps: int) -> tuple[int, int]:
    """Exact integer round-half-up CGST Rule 35 GST-first inclusive calculation."""
    num = gross_paise * rate_bps
    den = 10000 + rate_bps
    gst = num // den + (1 if 2 * (num % den) >= den else 0)
    return gross_paise - gst, gst


def check_push_wire_parity(
    repos_by_id: dict[str, dict[str, Any]],
    mode: str,
    overrides: dict[str, Path] | None = None,
) -> list[str]:
    contract = load_json(ROOT / "contracts" / "push-wire-v1.json")
    failures: list[str] = []
    transports: list[str] = contract["transports"]
    platforms: list[str] = contract["platforms"]

    if contract.get("max_payload_bytes") != 4096:
        failures.append("[push-wire-v1] Contract max_payload_bytes must remain 4096")
    for ep in contract.get("endpoints", []):
        if not re.match(r"^(GET|POST|PUT|PATCH|DELETE) /api/v1/", ep):
            failures.append(f"[push-wire-v1] Invalid endpoint format in contract: '{ep}'")

    for repo_id, rel_path in contract["implementations"].items():
        repo_entry = repos_by_id[repo_id]
        try:
            text = fetch_repo_file(repo_entry, rel_path, mode, overrides)
        except Exception as exc:
            failures.append(f"[push-wire-v1] Unable to load {repo_id}:{rel_path}: {exc}")
            continue

        for t in transports:
            if not _has_quoted_token(text, t):
                failures.append(f"[push-wire-v1] {repo_id} ({rel_path}) missing transport '{t}'")
        for p in platforms:
            if not _has_quoted_token(text, p):
                failures.append(f"[push-wire-v1] {repo_id} ({rel_path}) missing platform '{p}'")

    # Verify 4096-byte payload limit in go-app-kit
    try:
        go_push = fetch_repo_file(repos_by_id["go-app-kit"], contract["implementations"]["go-app-kit"], mode, overrides)
        if "4096" not in go_push:
            failures.append("[push-wire-v1] go-app-kit missing 4096-byte MaxPushPayloadBytes ceiling")
    except Exception as exc:
        failures.append(f"[push-wire-v1] Unable to verify 4096-byte ceiling in go-app-kit: {exc}")

    return failures


def check_sdui_wire_parity(
    repos_by_id: dict[str, dict[str, Any]],
    mode: str,
    overrides: dict[str, Path] | None = None,
) -> list[str]:
    contract = load_json(ROOT / "contracts" / "sdui-wire-v1.json")
    failures: list[str] = []

    for key in ("snippet_types_count", "action_types_count", "compose_atoms_count", "kmp_publishable_modules_count"):
        if not isinstance(contract.get(key), int) or contract[key] <= 0:
            failures.append(f"[sdui-wire-v1] Contract field '{key}' must be a positive integer")

    kmp_llms = fetch_repo_file(repos_by_id["kmp"], "llms.txt", mode, overrides)
    bff_agents = fetch_repo_file(repos_by_id["sdui-bff"], "AGENTS.md", mode, overrides)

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


def _check_india_payment_codes(
    contract: dict[str, Any],
    repos_by_id: dict[str, dict[str, Any]],
    mode: str,
    overrides: dict[str, Path] | None = None,
) -> list[str]:
    failures: list[str] = []
    routes: dict[str, str] = contract.get("tds_payment_code_routes", {})
    if not routes:
        return ["[india-tax-kyc-v1] Contract missing tds_payment_code_routes"]

    targets = [
        ("go-fintech-india", "tds.go"),
        ("react-libs", "packages/india/src/tds-registry.ts"),
    ]
    for repo_id, rel_path in targets:
        try:
            text = fetch_repo_file(repos_by_id[repo_id], rel_path, mode, overrides)
        except Exception as exc:
            failures.append(f"[india-tax-kyc-v1] Unable to load {repo_id}:{rel_path}: {exc}")
            continue
        for route_name, code in routes.items():
            if not _has_quoted_token(text, code):
                failures.append(
                    f"[india-tax-kyc-v1] {repo_id} ({rel_path}) missing payment code '{code}' for '{route_name}'"
                )
        for amb in contract.get("ambiguous_tds_payment_sections", []):
            if not _has_quoted_token(text, amb):
                failures.append(
                    f"[india-tax-kyc-v1] {repo_id} ({rel_path}) missing fail-closed ambiguous section '{amb}'"
                )
    return failures


def _check_india_golden_vectors(
    contract: dict[str, Any],
    repos_by_id: dict[str, dict[str, Any]],
    mode: str,
    overrides: dict[str, Path] | None = None,
) -> list[str]:
    failures: list[str] = []
    fixtures: list[dict[str, Any]] = contract.get("golden_vector_fixtures", [])
    if len(fixtures) < 3:
        return ["[india-tax-kyc-v1] Contract must declare at least 3 shared golden_vector_fixtures"]

    for fx in fixtures:
        name = fx["name"]
        expected_count = int(fx["vectors"])
        try:
            go_bytes = fetch_repo_bytes(repos_by_id["go-fintech-india"], fx["go_path"], mode, overrides)
        except Exception as exc:
            failures.append(f"[india-tax-kyc-v1] Unable to load go-fintech-india:{fx['go_path']}: {exc}")
            continue
        try:
            ts_bytes = fetch_repo_bytes(repos_by_id["react-libs"], fx["ts_path"], mode, overrides)
        except Exception as exc:
            failures.append(f"[india-tax-kyc-v1] Unable to load react-libs:{fx['ts_path']}: {exc}")
            continue

        go_sha = hashlib.sha256(go_bytes).hexdigest()
        ts_sha = hashlib.sha256(ts_bytes).hexdigest()
        if go_sha != ts_sha:
            failures.append(
                f"[india-tax-kyc-v1] Golden vector SHA-256 drift in {name}: "
                f"go-fintech-india={go_sha[:16]} != react-libs={ts_sha[:16]}"
            )
            continue

        try:
            doc = json.loads(go_bytes.decode("utf-8"))
        except Exception as exc:
            failures.append(f"[india-tax-kyc-v1] Invalid JSON in golden fixture {name}: {exc}")
            continue
        actual_count = len(doc.get("vectors", [])) if isinstance(doc, dict) else 0
        if actual_count != expected_count:
            failures.append(
                f"[india-tax-kyc-v1] Golden fixture {name} vector count mismatch: "
                f"expected {expected_count}, got {actual_count}"
            )
    return failures


def check_india_tax_kyc_parity(
    repos_by_id: dict[str, dict[str, Any]],
    mode: str,
    overrides: dict[str, Path] | None = None,
) -> tuple[list[str], list[str]]:
    contract = load_json(ROOT / "contracts" / "india-tax-kyc-v1.json")
    failures: list[str] = []
    advisories: list[str] = []

    # 1. Structural & mathematical verification of CGST Rule 35 golden vectors
    vectors = contract.get("cgst_rule_35_inclusive", {}).get("golden_vectors", [])
    if len(vectors) < 2:
        failures.append("[india-tax-kyc-v1] Contract must define at least 2 CGST Rule 35 golden vectors")
    for vec in vectors:
        gross = int(vec["gross_paise"])
        rate_bps = int(vec["rate_bps"])
        exp_taxable = int(vec["taxable_paise"])
        exp_gst = int(vec["gst_paise"])
        got_taxable, got_gst = _cgst_rule_35_inclusive(gross, rate_bps)
        if (got_taxable, got_gst) != (exp_taxable, exp_gst) or (got_taxable + got_gst) != gross:
            failures.append(
                f"[india-tax-kyc-v1] CGST Rule 35 golden vector mismatch for {gross}@{rate_bps}bps: "
                f"expected {exp_taxable}/{exp_gst}, computed {got_taxable}/{got_gst}"
            )

    # 2. Structural validator definitions in contract
    validators = contract.get("validators", {})
    if validators.get("gstin", {}).get("position_13_charset") != "[1-9A-Z]":
        failures.append("[india-tax-kyc-v1] GSTIN position_13_charset must be '[1-9A-Z]'")
    if validators.get("pan", {}).get("position_4_entity_charset") != "[ABCFGHLJPT]":
        failures.append("[india-tax-kyc-v1] PAN position_4_entity_charset must be '[ABCFGHLJPT]'")
    if validators.get("upi", {}).get("handle_charset") != "[a-zA-Z0-9]":
        failures.append("[india-tax-kyc-v1] UPI handle_charset must be '[a-zA-Z0-9]'")
    ist = contract.get("ist_cutoff_rule", {})
    if ist.get("offset_seconds") != 19800 or ist.get("offset_ms") != 19800000:
        failures.append("[india-tax-kyc-v1] IST cutoff offset must be +19800s / 19800000ms")

    # 3. Verify all 10 canonical TDS sections in go-fintech-india/tds.go
    try:
        tds_go = fetch_repo_file(repos_by_id["go-fintech-india"], "tds.go", mode, overrides)
        for sec in contract["tds_sections"]:
            if not _has_quoted_token(tds_go, sec):
                failures.append(f"[india-tax-kyc-v1] go-fintech-india (tds.go) missing TDS section '{sec}'")
    except Exception as exc:
        failures.append(f"[india-tax-kyc-v1] Unable to load go-fintech-india:tds.go: {exc}")

    # 4. Verify UPI alphanumeric handle in go-fintech-india/upi.go
    try:
        upi_go = fetch_repo_file(repos_by_id["go-fintech-india"], "upi.go", mode, overrides)
        if "[a-zA-Z0-9]" not in upi_go:
            failures.append("[india-tax-kyc-v1] go-fintech-india (upi.go) missing alphanumeric handle [a-zA-Z0-9]")
    except Exception as exc:
        failures.append(f"[india-tax-kyc-v1] Unable to load go-fintech-india:upi.go: {exc}")

    # 5. Verify GSTIN pos-13 & IST cutoff in react-libs
    try:
        val_ts = fetch_repo_file(repos_by_id["react-libs"], "packages/india/src/validators.ts", mode, overrides)
        if "[1-9A-Z]" not in val_ts:
            failures.append("[india-tax-kyc-v1] react-libs (validators.ts) missing GSTIN pos-13 [1-9A-Z]")
        if "[ABCFGHLJPT]" not in val_ts:
            advisories.append(
                "[india-tax-kyc-v1] pending extended parity upstream: react-libs (packages/india/src/validators.ts) "
                "does not yet restrict PAN 4th char to ITD [ABCFGHLJPT]"
            )
    except Exception as exc:
        failures.append(f"[india-tax-kyc-v1] Unable to load react-libs:packages/india/src/validators.ts: {exc}")

    try:
        dt_ts = fetch_repo_file(repos_by_id["react-libs"], "packages/india/src/datetime-money.ts", mode, overrides)
        if "19_800_000" not in dt_ts and "19800000" not in dt_ts:
            failures.append("[india-tax-kyc-v1] react-libs (datetime-money.ts) missing IST fixed offset 19_800_000")
        if "2026-04-01" not in dt_ts:
            failures.append("[india-tax-kyc-v1] react-libs (datetime-money.ts) missing ITA 2025 IST cutoff 2026-04-01")
    except Exception as exc:
        failures.append(f"[india-tax-kyc-v1] Unable to load react-libs:packages/india/src/datetime-money.ts: {exc}")

    # 6. Extended cross-repo parity checks (advisory until merged on upstream main, hard under --strict-parity)
    try:
        gst_go = fetch_repo_file(repos_by_id["go-fintech-india"], "gst_tax.go", mode, overrides)
        if "CalculateTaxableFromInclusive" not in gst_go:
            advisories.append(
                "[india-tax-kyc-v1] pending extended parity upstream: go-fintech-india (gst_tax.go) "
                "does not yet export CalculateTaxableFromInclusive (CGST Rule 35)"
            )
    except Exception as exc:
        failures.append(f"[india-tax-kyc-v1] Unable to load go-fintech-india:gst_tax.go: {exc}")

    try:
        upi_ts = fetch_repo_file(repos_by_id["react-libs"], "packages/india/src/upi.ts", mode, overrides)
        has_alnum_handle = "@[a-zA-Z0-9]" in upi_ts or bool(
            re.search(r"UPI_PSP_HANDLE_REGEX\s*=\s*/\^\[a-zA-Z0-9\]", upi_ts)
        )
        if not has_alnum_handle:
            advisories.append(
                "[india-tax-kyc-v1] pending extended parity upstream: react-libs (packages/india/src/upi.ts) "
                "does not yet allow alphanumeric UPI handles [a-zA-Z0-9]"
            )
    except Exception as exc:
        failures.append(f"[india-tax-kyc-v1] Unable to load react-libs:packages/india/src/upi.ts: {exc}")

    # 7. Verify ITA 2025 Section 393(1) payment-code routes and SHA-256 byte-identity of shared golden vectors
    failures.extend(_check_india_payment_codes(contract, repos_by_id, mode, overrides))
    failures.extend(_check_india_golden_vectors(contract, repos_by_id, mode, overrides))

    return failures, advisories


def check_impersonation_wire_parity(
    repos_by_id: dict[str, dict[str, Any]],
    mode: str,
    overrides: dict[str, Path] | None = None,
) -> tuple[list[str], list[str]]:
    contract = load_json(ROOT / "contracts" / "impersonation-wire-v1.json")
    failures: list[str] = []
    advisories: list[str] = []

    if contract.get("default_mode") != "read_only":
        failures.append("[impersonation-wire-v1] Contract default_mode must fail-closed to 'read_only'")

    headers = contract.get("headers", {})
    error_codes = contract.get("error_codes", [])
    modes = contract.get("modes", [])

    # 1. Verify go-libs/impersonation/impersonation.go
    try:
        go_imp = fetch_repo_file(repos_by_id["go-libs"], "impersonation/impersonation.go", mode, overrides)
        for tok in [headers["active"], headers["mode"], *error_codes, *modes]:
            if not _has_quoted_token(go_imp, tok):
                failures.append(f"[impersonation-wire-v1] go-libs (impersonation.go) missing canonical token '{tok}'")
        for field in ("session_id", "tenant_id", "expires_at"):
            if f'json:"{field}' not in go_imp:
                failures.append(f"[impersonation-wire-v1] go-libs (impersonation.go) missing JSON tag '{field}'")
    except Exception as exc:
        failures.append(f"[impersonation-wire-v1] Unable to load go-libs:impersonation/impersonation.go: {exc}")

    # 2. Verify react-libs/packages/auth/src/core/impersonation.ts
    try:
        ts_imp = fetch_repo_file(repos_by_id["react-libs"], "packages/auth/src/core/impersonation.ts", mode, overrides)
        for m in modes:
            if not _has_quoted_token(ts_imp, m):
                failures.append(f"[impersonation-wire-v1] react-libs (impersonation.ts) missing mode '{m}'")
        for sym in ("expires_at", "toEpochMs", "parseImpersonationClaim"):
            if sym not in ts_imp:
                failures.append(f"[impersonation-wire-v1] react-libs (impersonation.ts) missing symbol '{sym}'")

        # Extended cross-repo parity checks: RFC 3339 string parsing inside toEpochMs + session_id/tenant_id forwarding
        to_epoch_m = re.search(r"function\s+toEpochMs\b[\s\S]{0,600}", ts_imp)
        to_epoch_body = to_epoch_m.group(0) if to_epoch_m else ts_imp
        if "Date.parse" not in to_epoch_body and "new Date(" not in to_epoch_body:
            advisories.append(
                "[impersonation-wire-v1] pending extended parity upstream: react-libs (impersonation.ts) "
                "toEpochMs does not yet parse RFC 3339 string expires_at values"
            )
        for field in ("session_id", "tenant_id"):
            if field not in ts_imp:
                advisories.append(
                    f"[impersonation-wire-v1] pending extended parity upstream: react-libs (impersonation.ts) "
                    f"does not yet propagate '{field}'"
                )
    except Exception as exc:
        failures.append(f"[impersonation-wire-v1] Unable to load react-libs:packages/auth/src/core/impersonation.ts: {exc}")

    return failures, advisories


def check_http_envelope_parity(
    repos_by_id: dict[str, dict[str, Any]],
    mode: str,
    overrides: dict[str, Path] | None = None,
) -> tuple[list[str], list[str]]:
    contract = load_json(ROOT / "contracts" / "http-envelope-v1.json")
    failures: list[str] = []
    advisories: list[str] = []

    headers = contract.get("headers", {})
    policy = contract.get("error_envelope", {}).get("opaque_500_policy", {})
    if policy.get("forbid_raw_error_leak") is not True or policy.get("http_status") != 500:
        failures.append("[http-envelope-v1] Contract must enforce opaque_500_policy with forbid_raw_error_leak=true")

    # 1. go-libs canonical headers
    go_checks = [
        ("requestid/requestid.go", [headers["request_id"]], False),
        ("httpmw/tenant.go", [headers["tenant_id"]], True),
        ("etag/etag.go", [headers["app_version"], headers["page_version"], headers["client_app_version"]], False),
        ("ratelimit/limiter.go", ["RateLimit-Remaining", headers["retry_after"]], False),
    ]
    for rel_path, expected_headers, ci in go_checks:
        try:
            txt = fetch_repo_file(repos_by_id["go-libs"], rel_path, mode, overrides)
            for h in expected_headers:
                if not _has_quoted_token(txt, h, case_insensitive=ci):
                    failures.append(f"[http-envelope-v1] go-libs ({rel_path}) missing header '{h}'")
        except Exception as exc:
            failures.append(f"[http-envelope-v1] Unable to load go-libs:{rel_path}: {exc}")

    # Extended cross-repo parity checks: opaque HTTP 500 error policy on go-libs/httputil/response.go
    try:
        resp_go = fetch_repo_file(repos_by_id["go-libs"], "httputil/response.go", mode, overrides)
        if re.search(r"StatusInternalServerError,\s*ErrResponse\{\s*Error:\s*err\.Error\(\)", resp_go):
            advisories.append(
                "[http-envelope-v1] pending extended parity upstream: go-libs (httputil/response.go) "
                "ErrorFromDomain still exposes raw err.Error() on unclassified HTTP 500 responses"
            )
    except Exception as exc:
        failures.append(f"[http-envelope-v1] Unable to load go-libs:httputil/response.go: {exc}")

    # 2. sdui-bff X-Tenant-ID propagation
    try:
        bff_router = fetch_repo_file(repos_by_id["sdui-bff"], "internal/handler/router.go", mode, overrides)
        if not _has_quoted_token(bff_router, headers["tenant_id"], case_insensitive=True):
            failures.append(f"[http-envelope-v1] sdui-bff (internal/handler/router.go) missing header '{headers['tenant_id']}'")
    except Exception as exc:
        failures.append(f"[http-envelope-v1] Unable to load sdui-bff:internal/handler/router.go: {exc}")

    # 3. kmp network & BFF CORS/ETag headers
    try:
        kmp_http = fetch_repo_file(
            repos_by_id["kmp"],
            "kmp/network/src/commonMain/kotlin/dev/abeta/kmp/network/client/HttpClientFactory.kt",
            mode,
            overrides,
        )
        if not _has_quoted_token(kmp_http, headers["client_app_version"]):
            failures.append(f"[http-envelope-v1] kmp (HttpClientFactory.kt) missing header '{headers['client_app_version']}'")
    except Exception as exc:
        failures.append(f"[http-envelope-v1] Unable to load kmp:HttpClientFactory.kt: {exc}")

    try:
        kmp_cors = fetch_repo_file(repos_by_id["kmp"], "bff/pkg/sdui/server/cors.go", mode, overrides)
        for h in (
            headers["request_id"],
            headers["app_version"],
            headers["page_version"],
            headers["client_app_version"],
            "RateLimit-Remaining",
            headers["retry_after"],
        ):
            if not _has_quoted_token(kmp_cors, h):
                failures.append(f"[http-envelope-v1] kmp (bff/pkg/sdui/server/cors.go) missing header '{h}'")
    except Exception as exc:
        failures.append(f"[http-envelope-v1] Unable to load kmp:bff/pkg/sdui/server/cors.go: {exc}")

    # 4. react-libs X-Tenant-ID forwarding
    try:
        rl_transport = fetch_repo_file(repos_by_id["react-libs"], "packages/push/src/transport.ts", mode, overrides)
        if not _has_quoted_token(rl_transport, headers["tenant_id"], case_insensitive=True):
            failures.append(f"[http-envelope-v1] react-libs (packages/push/src/transport.ts) missing header '{headers['tenant_id']}'")
    except Exception as exc:
        failures.append(f"[http-envelope-v1] Unable to load react-libs:packages/push/src/transport.ts: {exc}")

    return failures, advisories


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify cross-repo wire parity across Abeta-dev.")
    parser.add_argument("--mode", choices=["local", "remote", "auto"], default="auto")
    parser.add_argument(
        "--override-repo",
        action="append",
        default=[],
        metavar="REPO_ID=DIR",
        help="Read files for REPO_ID from local DIR (e.g. a PR checkout) instead of GitHub main.",
    )
    parser.add_argument(
        "--strict-parity",
        "--strict-wave2",
        dest="strict_parity",
        action="store_true",
        help="Treat extended cross-repo parity advisories as hard failures (--strict-wave2 kept as backwards-compatible alias).",
    )
    args = parser.parse_args()

    reg = load_json(ROOT / "registry" / "repos.json")
    repos_by_id = {r["id"]: r for r in reg["repositories"]}
    overrides = parse_overrides(args.override_repo, set(repos_by_id))

    failures: list[str] = []
    advisories: list[str] = []

    failures.extend(check_push_wire_parity(repos_by_id, args.mode, overrides))
    failures.extend(check_sdui_wire_parity(repos_by_id, args.mode, overrides))

    for checker in (
        check_india_tax_kyc_parity,
        check_impersonation_wire_parity,
        check_http_envelope_parity,
    ):
        f_list, a_list = checker(repos_by_id, args.mode, overrides)
        failures.extend(f_list)
        advisories.extend(a_list)

    if args.strict_parity and advisories:
        failures.extend(advisories)
        advisories = []

    if failures:
        print("FAIL: Cross-repo wire-parity violations detected:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1

    if advisories:
        print(f"ADVISORY ({len(advisories)} extended cross-repo parity target(s); enforce with --strict-parity):")
        for a in advisories:
            print(f"  ~ {a}")

    override_note = f" [overrides: {', '.join(sorted(overrides))}]" if overrides else ""
    print(
        "PASS: Cross-repo wire parity verified 100% "
        "(push-wire-v1, sdui-wire-v1, india-tax-kyc-v1, impersonation-wire-v1, http-envelope-v1)"
        f"{override_note}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
