#!/usr/bin/env python3
"""Unit tests for harness/ruthless_pr_audit.py covering SOLID, DRY, Cohesion, Footprint & Performance."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from harness.ruthless_pr_audit import _import_block_ends, _import_block_starts, audit_paths, render_markdown


class TestRuthlessPRAudit(unittest.TestCase):
    def _write_and_audit(self, files: dict[str, str], clone_window: int = 6):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = []
            for rel, content in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
                paths.append(p)
            return audit_paths(root, paths, clone_window=clone_window)

    def test_detects_go_perf_and_correctness_antipatterns(self) -> None:
        findings = self._write_and_audit(
            {
                "pkg/bad.go": """package pkg
import (
	"regexp"
	"runtime"
	"sort"
	"strings"
	"github.com/google/uuid"
)

type Res struct {
	ID uuid.UUID `json:"id,omitempty"`
}

func HotPath(s string, xs []int) uint64 {
	r := strings.NewReplacer("a", "b")
	_ = r.Replace(s)
	_ = regexp.MustCompile("^[a-z]+$")
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	sort.Slice(xs, func(i, j int) bool { return xs[i] < xs[j] })
	return m.Alloc
}
"""
            }
        )
        rules = {f.rule for f in findings}
        self.assertIn("go-uuid-omitzero", rules)
        self.assertIn("go-hoist-replacer", rules)
        self.assertIn("go-hoist-regexp", rules)
        self.assertIn("go-no-stw-readmemstats", rules)
        self.assertIn("go-prefer-slices-sortfunc", rules)

    def test_detects_dry_clone_across_packages(self) -> None:
        shared_block = """func resolvePolicy(allow bool, blocked []string, methods []string) []string {
	result := make([]string, 0, len(blocked)+len(methods))
	if allow && len(blocked) == 0 {
		result = append(result, "/auth/password", "/auth/mfa", "/billing/payouts")
	}
	for _, b := range blocked {
		if len(b) > 0 {
			result = append(result, b)
		}
	}
	return result
}
"""
        findings = self._write_and_audit(
            {
                "ginmw/imp.go": "package ginmw\n\n" + shared_block,
                "httpmw/imp.go": "package httpmw\n\n" + shared_block,
            },
            clone_window=6,
        )
        self.assertTrue(any(f.rule == "duplicate-code-block" and f.category == "DRY" for f in findings))

    def test_identical_go_import_blocks_are_not_clones(self) -> None:
        imports = "\n".join(f'\t"example.com/mod/pkg{i}"' for i in range(14))
        files = {
            f"svc/{name}/{name}.go": f"package {name}\n\nimport (\n{imports}\n)\n\nfunc {name.title()}() int {{ return {i} }}\n"
            for i, name in enumerate(["alpha", "beta"])
        }
        findings = self._write_and_audit(files, clone_window=10)
        self.assertFalse(any(f.rule == "duplicate-code-block" for f in findings), findings)

    def test_identical_multiline_ts_imports_are_not_clones(self) -> None:
        names = ",\n".join(f"  sharedDomainContractHelper{i}" for i in range(14))
        body = f"import {{\n{names},\n}} from './things';\n\nexport const v = 1;\n"
        findings = self._write_and_audit({"src/a.ts": body, "src/b.ts": body.replace("v = 1", "w = 2")}, clone_window=10)
        self.assertFalse(any(f.rule == "duplicate-code-block" for f in findings), findings)

    def test_code_after_go_import_block_is_still_checked_for_clones(self) -> None:
        logic = "\n".join(f"\tx{i} := compute{i}(input, offset, \"value-{i}\")" for i in range(12))
        files = {
            f"svc/{name}/{name}.go": f"package {name}\n\nimport (\n\t\"fmt\"\n)\n\nfunc Run(input, offset int) {{\n{logic}\n\tfmt.Println(x0)\n}}\n"
            for name in ["alpha", "beta"]
        }
        findings = self._write_and_audit(files, clone_window=10)
        self.assertTrue(any(f.rule == "duplicate-code-block" for f in findings))

    def test_identical_multiline_ts_type_and_default_named_imports_are_not_clones(self) -> None:
        names = ",\n".join(f"  SharedDomainContractType{i}" for i in range(14))
        hooks = ",\n".join(f"  useSharedDomainContractHook{i}" for i in range(14))
        body = (
            f"import type {{\n{names},\n}} from './types';\n"
            f"import React, {{\n{hooks},\n}} from 'react';\n\nexport const v = 1;\n"
        )
        findings = self._write_and_audit({"src/a.ts": body, "src/b.tsx": body.replace("v = 1", "w = 2")}, clone_window=10)
        self.assertFalse(any(f.rule == "duplicate-code-block" for f in findings), findings)

    @staticmethod
    def _ts_logic_after(import_block: str) -> tuple[str, int]:
        logic = "\n".join(f"const x{i} = compute{i}(input, offset, 'value-{i}')" for i in range(12))
        body = f"{import_block}\nexport function run(input: number, offset: number) {{\n{logic}\n}}\n"
        first_logic_line = import_block.count("\n") + 2
        return body, first_logic_line

    def test_semi_false_ts_import_does_not_hide_later_clones(self) -> None:
        # Prettier `semi: false` with `}` and `from` on separate lines must close the block.
        names = ",\n".join(f"  thing{i}" for i in range(14))
        body, first_logic_line = self._ts_logic_after(f"import {{\n{names},\n}}\nfrom './things'\n")
        findings = self._write_and_audit({"src/a.ts": body, "src/b.ts": body}, clone_window=10)
        clones = [f for f in findings if f.rule == "duplicate-code-block"]
        self.assertTrue(clones, findings)
        self.assertTrue(all(f.line >= first_logic_line for f in clones), clones)

    def test_ts_import_without_space_before_from_does_not_hide_later_clones(self) -> None:
        body, _ = self._ts_logic_after("import { a }from './x'\n")
        findings = self._write_and_audit({"src/a.ts": body, "src/b.ts": body}, clone_window=10)
        self.assertTrue(any(f.rule == "duplicate-code-block" for f in findings), findings)

    def test_ts_import_from_url_closes_block(self) -> None:
        # `normalize_code_line` strips `//...`, so the specifier normalizes to `'https:`.
        body, _ = self._ts_logic_after("import {\n  a,\n  b,\n} from 'https://cdn.example.com/x.js';\n")
        findings = self._write_and_audit({"src/a.ts": body, "src/b.ts": body}, clone_window=10)
        self.assertTrue(any(f.rule == "duplicate-code-block" for f in findings), findings)

    def test_import_block_rules_are_stack_specific(self) -> None:
        self.assertTrue(_import_block_starts("go", "import ("))
        self.assertFalse(_import_block_starts("go", "import {"))
        self.assertFalse(_import_block_starts("react-ts", "import ("))
        self.assertTrue(_import_block_starts("react-ts", "import type {"))
        self.assertTrue(_import_block_starts("react-ts", "import React, {"))
        self.assertFalse(_import_block_starts("react-ts", "import { a } from './x'"))
        self.assertFalse(_import_block_starts("kotlin-kmp", "import ("))
        self.assertTrue(_import_block_ends("go", ")"))
        self.assertFalse(_import_block_ends("go", "} from './x';"))
        self.assertFalse(_import_block_ends("react-ts", ")"))
        self.assertTrue(_import_block_ends("react-ts", "}from \"./x\""))
        self.assertTrue(_import_block_ends("react-ts", "from './x'"))
        self.assertFalse(_import_block_ends("react-ts", "fromage,"))

    def test_detects_react_ts_omnibus_import_and_on_lookup(self) -> None:
        findings = self._write_and_audit(
            {
                "packages/auth/src/flags.ts": """import { Button } from '@abeta.dev/react-libs';
export function lookup(flags: Record<string, boolean>, target: string): boolean {
  for (const [k, v] of Object.entries(flags)) {
    if (k === target) {
      return v;
    }
  }
  return Boolean(Button);
}
"""
            }
        )
        rules = {f.rule for f in findings}
        self.assertIn("react-no-omnibus-import", rules)
        self.assertIn("ts-o1-own-property-lookup", rules)

    def test_detects_kotlin_kmp_coroutine_antipatterns(self) -> None:
        findings = self._write_and_audit(
            {
                "kmp/core/src/commonMain/kotlin/Loader.kt": """package dev.abeta.core
fun loadSync() = runBlocking {
    try {
        fetch()
    } catch (e: Exception) {
        logError(e)
    }
}
"""
            }
        )
        rules = {f.rule for f in findings}
        self.assertIn("kmp-no-runblocking", rules)
        self.assertIn("kmp-rethrow-cancellation", rules)

    def test_detects_promql_clamp_and_serverless_scope_gaps(self) -> None:
        findings = self._write_and_audit(
            {
                "deploy/prometheus/alerts.yml": """groups:
  - name: db
    rules:
      - alert: ServerlessDBPoolWaitLatencyHigh
        expr: (pgxpool_acquired_conns / pgxpool_max_conns) > 0.80
        for: 5m
"""
            }
        )
        rules = {f.rule for f in findings}
        self.assertIn("promql-clamp-min-divisor", rules)
        self.assertIn("promql-serverless-pool-scope", rules)

    def test_clean_code_passes_with_zero_findings(self) -> None:
        findings = self._write_and_audit(
            {
                "pkg/clean.go": """package pkg
import "strings"
var escaper = strings.NewReplacer("a", "b")
func Clean(s string) string {
	return escaper.Replace(s)
}
"""
            }
        )
        self.assertEqual(findings, [])
        self.assertIn("PASS", render_markdown(findings, 1))

    def test_detects_go_parsefloat_nan_inf_and_dialtls_gaps(self) -> None:
        findings = self._write_and_audit(
            {
                "pkg/risk.go": """package pkg
import (
	"math"
	"net/http"
	"strconv"
)

func ParseUPIAmount(rawAmount string) (float64, bool) {
	amtVal, err := strconv.ParseFloat(rawAmount, 64)
	if err != nil || amtVal <= 0 {
		return 0, false
	}
	return amtVal, true
}

func ParseRateOnlyNaN(rawRate string) (float64, bool) {
	rate, err := strconv.ParseFloat(rawRate, 64)
	if err != nil || math.IsNaN(rate) || rate <= 0 {
		return 0, false
	}
	return rate, true
}

func UnsafeClone(base *http.Transport) *http.Transport {
	tr := base.Clone()
	tr.DialTLSContext = nil
	return tr
}
"""
            }
        )
        rules = [f.rule for f in findings]
        self.assertEqual(rules.count("go-parsefloat-nan-inf-guard"), 2)
        self.assertEqual(rules.count("go-clear-dialtls-with-dialtlscontext"), 1)

    def test_clean_go_parsefloat_and_dialtls_produce_zero_findings(self) -> None:
        findings = self._write_and_audit(
            {
                "pkg/safe.go": """package pkg
import (
	"math"
	"net/http"
	"strconv"
)

func ParseSafeAmount(rawAmount string) (float64, bool) {
	amtVal, err := strconv.ParseFloat(rawAmount, 64)
	if err != nil || math.IsNaN(amtVal) || math.IsInf(amtVal, 0) || amtVal <= 0 {
		return 0, false
	}
	return amtVal, true
}

func ParseQuality(qParam string) (float64, bool) {
	val, err := strconv.ParseFloat(qParam, 64)
	if err != nil || math.IsNaN(val) || val < 0 || val > 1 {
		return 0, false
	}
	return val, true
}

func SafeClone(base *http.Transport) *http.Transport {
	tr := base.Clone()
	tr.DialTLSContext = nil
	tr.DialTLS = nil
	return tr
}
"""
            }
        )
        self.assertEqual(findings, [])

    def test_detects_ts_eventsource_paired_with_auth_headers(self) -> None:
        bad_findings = self._write_and_audit(
            {
                "packages/push/src/bad-sse.ts": """export function openStream(url: string, token: string): EventSource {
  const headers = getAuthHeaders(token);
  void headers;
  return new EventSource(url, { withCredentials: true });
}
""",
                "packages/push/src/bad-inline-sse.ts": """export function openDirect(url: string, token: string): EventSource {
  return new EventSource(url, {
    headers: { Authorization: `Bearer ${token}` },
  } as unknown as EventSourceInit);
}
""",
            }
        )
        rules = [f.rule for f in bad_findings]
        self.assertEqual(rules.count("ts-eventsource-auth-header"), 2)

        clean_findings = self._write_and_audit(
            {
                "packages/push/src/clean-cookie-sse.ts": """export function openCookieStream(url: string): EventSource {
  return new EventSource(url, { withCredentials: true });
}
""",
                "packages/push/src/clean-fetch-sse.ts": """export function openFetchStream(url: string, token: string) {
  return fetchEventSource(url, { headers: { Authorization: `Bearer ${token}` } });
}
""",
            }
        )
        self.assertEqual(clean_findings, [])

    def test_detects_tracking_prefixes_in_folders_files_and_symbols(self) -> None:
        findings = self._write_and_audit(
            {
                "internal/phase19/server_phase19.go": """package phase19
type Phase20Server struct{}
func ResetPhase19() {}
""",
                "packages/core/src/__tests__/v029-core-utils.test.ts": """export function helperRL01() { return 1; }
describe('Wave 6 utilities', () => {
  it('GL-01 handles empty input', () => {});
});
""",
                "packages/ui/src/data-sheet/__tests__/data-sheet-v031.test.tsx": """export const AB_HR_04_FLAG = true;
""",
                "gl-01/handler_test.go": """package gl01
import "testing"
func TestVerify_GL04_Header(t *testing.T) {}
func TestRecorder_AK02_Idempotency(t *testing.T) {}
func TestV013_Backoff(t *testing.T) {}
func TestV030Snippets(t *testing.T) {}
func TestTransform_V040Kinds(t *testing.T) {}
func TestUP11_RateLimit(t *testing.T) {}
func TestJIRA123_Fallback(t *testing.T) {}
""",
                "kmp/sample/src/commonTest/kotlin/wave6_builder.kt": """package dev.abeta.kmp
class Wave6Builder {
    fun wireContractsSerializeMatchingSduiBffV060Schema() {}
    fun wave6ExpressCommercePrimitives() {}
}
""",
            }
        )
        folder_rules = [f for f in findings if f.rule == "naming-no-tracking-prefix-folder"]
        file_rules = [f for f in findings if f.rule == "naming-no-tracking-prefix-file"]
        symbol_rules = [f for f in findings if f.rule == "naming-no-tracking-prefix-symbol"]

        self.assertTrue(all(f.severity == "HIGH" for f in folder_rules + file_rules + symbol_rules))
        self.assertGreaterEqual(len(folder_rules), 2)
        self.assertGreaterEqual(len(file_rules), 4)
        self.assertGreaterEqual(len(symbol_rules), 12)

    def test_detects_camelcase_files_uppercase_constants_backtick_and_subtest_bypasses(self) -> None:
        findings = self._write_and_audit(
            {
                "kmp/sample/src/commonTest/kotlin/Wave6BuilderTest.kt": """package dev.abeta.kmp
class SampleSuite {
    fun `wave6 renders card`() {}
    fun `GL-01 handles empty payload`() {}
}
""",
                "packages/ui/src/DataSheetV031.tsx": """export const PHASE_19_ENABLED = true;
export const WAVE_6_FLAG = false;
it("fetches https://api.example.com for GL-01 audit", () => {});
it(`verifies Phase 19 fallback`, () => {});
""",
                "internal/Phase20Server.go": """package internal
import "testing"
func TestGl01Handler(t *testing.T) {
    t.Run("Wave 6 retry", func(t *testing.T) {})
}
""",
            }
        )
        file_rules = [f for f in findings if f.rule == "naming-no-tracking-prefix-file"]
        symbol_rules = [f for f in findings if f.rule == "naming-no-tracking-prefix-symbol"]
        self.assertEqual(len(file_rules), 3)
        self.assertGreaterEqual(len(symbol_rules), 8)

    def test_allows_clean_domain_paths_and_technical_identifiers(self) -> None:
        findings = self._write_and_audit(
            {
                "api/v1/contracts/push-wire-v1.json": '{"version": 1}\n',
                "migrations/001_initial_schema.sql": "CREATE TABLE t (id INT);\n",
                "docs/adr/0001-architecture.md": "# ADR 0001\n",
                "CHANGELOG.md": "# Changelog\n",
                "pkg/v2/crypto_test.go": """package v2
import "testing"
type HashVersionV2 struct{}
func ComputeHashV2() string { return "" }
func VerifySHA256AndP256DH() bool { return true }
func SignES256HS256RS256() bool { return true }
func NewH2CServerB2BS3HTTP2() {}
func TestRealIPAndUUIDv7(t *testing.T) {
    t.Run("Graph API v21.0 endpoint", func(t *testing.T) {})
}
""",
                "packages/core/src/__tests__/core-utils.test.ts": """describe('core HTTP2 and SHA256 utilities', () => {
  it('verifies P256DH key serialization in v1.1 payloads', () => {});
});
""",
            }
        )
        naming_findings = [f for f in findings if f.category == "NAMING"]
        self.assertEqual(naming_findings, [])

    def test_kotlin_expression_body_functions_do_not_bleed_into_next_block_function(self) -> None:
        expr_lines = "\n".join(f"            item({i})," for i in range(45))
        block_lines = "\n".join(f"        val x{i} = {i}" for i in range(45))
        findings = self._write_and_audit(
            {
                "kmp/sample/src/main/kotlin/SampleHelpers.kt": f"""package dev.abeta.kmp.sample
internal object SampleHelpers {{
    private fun firstExpressionBody(): List<Int> =
        listOf(
{expr_lines}
        )

    private fun secondBlockBody(): Int {{
{block_lines}
        return x0
    }}
}}
"""
            }
        )
        cohesion = [f for f in findings if f.rule == "max-function-loc"]
        self.assertEqual(cohesion, [])

    def test_detects_go_security_and_solid_rules_with_clean_negatives(self) -> None:
        bad = self._write_and_audit(
            {
                "fileguard/bad_xml.go": """package fileguard
func checkRelAttrs(start xml.StartElement) {
    var relType string
    for _, attr := range start.Attr {
        switch attr.Name.Local {
        case "Type":
            relType = attr.Value
        }
    }
    _ = relType
}
""",
                "mongo/bad_filter.go": """package mongo
func validateFilterDoc(raw bson.Raw) error {
    _, err := raw.Elements()
    return err
}
""",
                "storage/s3/bad_meta.go": """package s3
func extractMeta(info ObjectInfo) map[string]string {
    out := map[string]string{}
    for k, v := range info.UserMetadata {
        k = strings.TrimPrefix(strings.ToLower(k), "x-amz-meta-")
        out[k] = v
    }
    return out
}
""",
                "telemetry/otlp/bad_loopback.go": """package otlp
func isLoopbackHost(host string) bool {
    ip, err := netip.ParseAddr(host)
    return err == nil && ip.Unmap().IsLoopback()
}
""",
                "tds/bad_params.go": """package tds
func evalThresholds(gross, priorFY, priorMonth, fyCap, monthCap int64, strict bool) int64 {
    return gross + priorFY + priorMonth + fyCap + monthCap
}
""",
            }
        )
        rules = {f.rule for f in bad}
        self.assertIn("go-xml-attr-scalar-overwrite", rules)
        self.assertIn("go-mongo-raw-bson-without-validate", rules)
        self.assertIn("go-s3-double-trim-amz-meta", rules)
        self.assertIn("go-netip-isloopback-zone-check", rules)
        self.assertIn("go-excessive-positional-primitives", rules)

        clean = self._write_and_audit(
            {
                "fileguard/good_xml.go": """package fileguard
func checkRelAttrs(start xml.StartElement) error {
    for _, attr := range start.Attr {
        if attr.Name.Space != "" {
            return ErrUnsafe
        }
        _ = attr.Name.Local
    }
    return nil
}

func checkImmediateReturnXML(start xml.StartElement) error {
    for _, attr := range start.Attr {
        if strings.EqualFold(attr.Name.Local, "ContentType") && strings.Contains(attr.Value, "macro") {
            return ErrMacro
        }
    }
    return nil
}
""",
                "mongo/good_filter.go": """package mongo
func validateFilterDoc(raw bson.Raw) error {
    if err := raw.Validate(); err != nil {
        return err
    }
    _, err := raw.Elements()
    return err
}
""",
                "telemetry/otlp/good_loopback.go": """package otlp
func isLoopbackHost(host string) bool {
    ip, err := netip.ParseAddr(host)
    return err == nil && ip.Zone() == "" && ip.Unmap().IsLoopback()
}
""",
            }
        )
        self.assertEqual(clean, [])

    def test_detects_react_ts_push_dockerfile_k8s_otel_and_pr_title_rules(self) -> None:
        bad = self._write_and_audit(
            {
                "packages/auth/src/context/bad-flags.tsx": """export function FlagProvider({ fetcher }: { fetcher: () => void }) {
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;
  return null;
}
""",
                "packages/push/src/fcm/bad-fcm.ts": """export class BadFcmAdapter {
  async getExistingSubscription() {
    return await this.sdk.getToken(messaging, { vapidKey: "k" });
  }
}
""",
                "packages/core/src/utils/validators.ts": """export function validatePositive(raw: string): boolean {
  return Number.parseFloat(raw) > 0;
}
""",
                "deploy/demo/Dockerfile": """FROM golang:1.26-alpine3.23 AS builder
WORKDIR /src
FROM alpine:3.21
WORKDIR /root/
ENTRYPOINT ["/app/demo"]
""",
                "deploy/k8s/netpol.yaml": """apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
spec:
  ingress:
    - from:
        - namespaceSelector: {}
      ports:
        - protocol: TCP
          port: 8888
""",
                "deploy/otel/otel-collector-config.yml": """service:
  telemetry:
    metrics:
      address: 0.0.0.0:8888
processors:
  tail_sampling:
    policies:
      - name: critical
        type: string_attribute
        string_attribute:
          key: url.path
          values: ["/api/v1/checkout"]
          enabled_regex_matching: false
""",
            }
        )
        rules = {f.rule for f in bad}
        self.assertIn("react-no-render-ref-mutation", rules)
        self.assertIn("push-fcm-gettoken-without-subscription-check", rules)
        self.assertIn("ts-parsefloat-validator-trailing-garbage", rules)
        self.assertIn("dockerfile-pin-patch-tag", rules)
        self.assertIn("dockerfile-require-non-root-user", rules)
        self.assertIn("k8s-netpol-wildcard-internal-ports", rules)
        self.assertIn("otel-deprecated-telemetry-address", rules)
        self.assertIn("otel-tail-sampling-exact-path-match", rules)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / "deploy/demo/Dockerfile"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(
                "FROM golang:1.26.0-alpine3.23 AS builder\n"
                "FROM alpine:3.21\n"
                "WORKDIR /app\n"
                "USER app\n",
                encoding="utf-8",
            )
            title_bad = audit_paths(root, [p], pr_title="fix(ui): crash fix & Phase 1 hardening")
            self.assertEqual([f.rule for f in title_bad], ["naming-no-tracking-prefix-pr-title"])
            title_clean = audit_paths(root, [p], pr_title="fix(ui): resolve pdfjs-dist v5 crash & a11y hardening")
            self.assertEqual(title_clean, [])


if __name__ == "__main__":
    unittest.main()
