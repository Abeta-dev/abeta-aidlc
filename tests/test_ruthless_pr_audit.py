#!/usr/bin/env python3
"""Unit tests for harness/ruthless_pr_audit.py covering SOLID, DRY, Cohesion, Footprint & Performance."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from harness.ruthless_pr_audit import audit_paths, render_markdown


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


if __name__ == "__main__":
    unittest.main()
