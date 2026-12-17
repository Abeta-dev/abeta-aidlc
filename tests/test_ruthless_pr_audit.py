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


if __name__ == "__main__":
    unittest.main()
