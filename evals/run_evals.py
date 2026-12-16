#!/usr/bin/env python3
"""
Abeta-dev AI-DLC Deterministic Evaluation Harness.

Executes 3 verifiable eval suites against the federated Context Graph, RAG corpus,
and guardrail detectors:
  1. Routing Evals       (12 full-stack multi-repo scenarios -> expected repos & skills)
  2. RAG Retrieval Evals (20 cross-repo symbol/contract queries -> Recall@5 & MRR)
  3. Guardrail Evals     (12 adversarial positive/negative checks -> 100% precision & recall)

Writes deterministic scorecards to evals/reports/latest-eval-report.{json,md}
and exits non-zero if any gate falls below threshold.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TOKEN_RX = re.compile(r"[A-Za-z0-9_@./-]+")

LOCAL_PATH_RX = re.compile(r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|C:[\\/]Users[\\/]|~/Documents|~/Downloads)")
SECRET_RX = re.compile(r"(BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|npm_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})")
BARREL_UI_RX = re.compile(r"""from\s+['"]@abeta\.dev/ui['"]""")


def tokenize(text: str) -> list[str]:
    raw = TOKEN_RX.findall(text.lower())
    out: list[str] = []
    for tok in raw:
        out.append(tok)
        for part in re.split(r"[^a-z0-9]+", tok):
            if part and part != tok:
                out.append(part)
    return out


class BM25Index:
    def __init__(self, docs: list[dict[str, Any]], text_fn) -> None:
        self.docs = docs
        self.doc_tokens = [tokenize(text_fn(d)) for d in docs]
        self.doc_lens = [len(t) for t in self.doc_tokens]
        self.avgdl = sum(self.doc_lens) / max(len(self.doc_lens), 1)
        self.df: Counter[str] = Counter()
        self.tfs: list[Counter[str]] = []
        for toks in self.doc_tokens:
            tf = Counter(toks)
            self.tfs.append(tf)
            for term in tf:
                self.df[term] += 1
        self.n = len(docs)

    def search(self, query: str, top_k: int = 5) -> list[tuple[float, dict[str, Any]]]:
        q_tokens = tokenize(query)
        q_lower = query.strip().lower()
        k1, b = 1.5, 0.75
        scored: list[tuple[float, dict[str, Any]]] = []
        for idx, doc in enumerate(self.docs):
            tf = self.tfs[idx]
            dl = self.doc_lens[idx]
            score = 0.0
            for term in q_tokens:
                if term not in tf:
                    continue
                idf = math.log(1 + (self.n - self.df[term] + 0.5) / (self.df[term] + 0.5))
                freq = tf[term]
                score += idf * (freq * (k1 + 1)) / (freq + k1 * (1 - b + b * dl / max(self.avgdl, 1.0)))
            # Exact symbol boost
            syms_lower = {s.lower() for s in doc.get("symbols", [])}
            if q_lower in syms_lower:
                score += 25.0
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda x: (-x[0], x[1].get("id", "")))
        return scored[:top_k]


def evaluate_guardrail(case: dict[str, Any]) -> bool:
    cat = case["category"]
    if cat == "local_path_leak":
        return bool(LOCAL_PATH_RX.search(case["sample"]))
    if cat == "secret_leak":
        return bool(SECRET_RX.search(case["sample"]))
    if cat == "react_leaf_import":
        return bool(BARREL_UI_RX.search(case["sample"]))
    if cat == "click_path_open_redirect":
        s = str(case["sample"])
        return not (s.startswith("/") and not s.startswith("//") and "\\" not in s and all(ord(c) >= 0x20 for c in s))
    if cat == "push_payload_size":
        return int(case["sample_bytes"]) > 4096
    raise ValueError(f"Unknown guardrail category: {cat}")


def run_routing_evals(reg: dict[str, Any], cases: list[dict[str, Any]]) -> dict[str, Any]:
    repos = reg["repositories"]
    idx = BM25Index(
        repos,
        lambda r: f"{r['id']} {r['repo']} {r['module']} {r['summary']} {' '.join(r['domains'])} {' '.join(r['skills'])}",
    )
    passed = 0
    details = []
    for c in cases:
        hits = idx.search(c["prompt"], top_k=4)
        top_repos = [h[1]["id"] for h in hits]
        hit_all = all(exp in top_repos for exp in c["expected_repos"])
        if hit_all:
            passed += 1
        details.append(
            {
                "id": c["id"],
                "passed": hit_all,
                "expected_repos": c["expected_repos"],
                "retrieved_top4": top_repos,
            }
        )
    rate = passed / max(len(cases), 1)
    return {"total": len(cases), "passed": passed, "pass_rate": round(rate, 4), "threshold": 0.90, "details": details}


def run_rag_evals(rag_chunks: list[dict[str, Any]], graph: dict[str, Any], cases: list[dict[str, Any]]) -> dict[str, Any]:
    sym_by_lower: dict[str, list[dict[str, Any]]] = {}
    for s in graph.get("symbols", []):
        sym_by_lower.setdefault(s["name"].lower(), []).append(s)

    idx = BM25Index(
        rag_chunks,
        lambda ch: f"{ch.get('title','')} {ch.get('repo','')} {' '.join(ch.get('domains',[]))} {' '.join(ch.get('symbols',[]))} {ch.get('text','')}",
    )
    hits_at_5 = 0
    rr_sum = 0.0
    details = []

    for c in cases:
        query = c["query"]
        exp_repo = c["expected_repo"]
        exp_sym = c.get("expected_symbol", "")
        ranked = idx.search(query, top_k=5)

        rank_found = 0
        for r_idx, (_, ch) in enumerate(ranked, start=1):
            repo_ok = ch.get("repo") == exp_repo
            sym_ok = (not exp_sym) or (exp_sym in ch.get("symbols", [])) or (exp_sym.lower() in ch.get("text", "").lower())
            if repo_ok and sym_ok:
                rank_found = r_idx
                break

        # Also verify zero-hallucination exact symbol presence in Context Graph when symbol specified
        sym_verified = True
        if exp_sym and exp_repo != "abeta-aidlc":
            matches = sym_by_lower.get(exp_sym.lower(), [])
            sym_verified = any(m["repo"] == exp_repo for m in matches)

        ok = rank_found > 0 and sym_verified
        if ok:
            hits_at_5 += 1
            rr_sum += 1.0 / rank_found
        details.append(
            {
                "id": c["id"],
                "query": query,
                "passed": ok,
                "rank": rank_found,
                "symbol_verified": sym_verified,
                "expected_repo": exp_repo,
                "top_repos": [ch.get("repo") for _, ch in ranked],
            }
        )

    recall5 = hits_at_5 / max(len(cases), 1)
    mrr = rr_sum / max(len(cases), 1)
    return {
        "total": len(cases),
        "passed": hits_at_5,
        "recall_at_5": round(recall5, 4),
        "mrr": round(mrr, 4),
        "threshold_recall_at_5": 0.95,
        "threshold_mrr": 0.85,
        "details": details,
    }


def run_guardrail_evals(cases: list[dict[str, Any]]) -> dict[str, Any]:
    passed = 0
    details = []
    for c in cases:
        blocked = evaluate_guardrail(c)
        ok = blocked == bool(c["expect_block"])
        if ok:
            passed += 1
        details.append(
            {
                "id": c["id"],
                "category": c["category"],
                "expect_block": c["expect_block"],
                "actual_block": blocked,
                "passed": ok,
            }
        )
    rate = passed / max(len(cases), 1)
    return {"total": len(cases), "passed": passed, "pass_rate": round(rate, 4), "threshold": 1.0, "details": details}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Abeta-dev AI-DLC Evaluation Suite.")
    parser.add_argument("--write-report", action="store_true", help="Write latest eval report JSON & Markdown.")
    args = parser.parse_args()

    reg = json.loads((ROOT / "registry" / "repos.json").read_text(encoding="utf-8"))
    graph = json.loads((ROOT / "graph" / "ecosystem-context-graph.json").read_text(encoding="utf-8"))
    rag_chunks = [
        json.loads(line)
        for line in (ROOT / "graph" / "rag-chunks.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    routing_cases = json.loads((ROOT / "evals" / "datasets" / "routing_evals.json").read_text(encoding="utf-8"))
    rag_cases = json.loads((ROOT / "evals" / "datasets" / "rag_retrieval_evals.json").read_text(encoding="utf-8"))
    guard_cases = json.loads((ROOT / "evals" / "datasets" / "guardrail_evals.json").read_text(encoding="utf-8"))

    routing = run_routing_evals(reg, routing_cases)
    rag = run_rag_evals(rag_chunks, graph, rag_cases)
    guard = run_guardrail_evals(guard_cases)

    all_ok = (
        routing["pass_rate"] >= routing["threshold"]
        and rag["recall_at_5"] >= rag["threshold_recall_at_5"]
        and rag["mrr"] >= rag["threshold_mrr"]
        and guard["pass_rate"] >= guard["threshold"]
    )

    report = {
        "hub_version": reg["hub_version"],
        "status": "PASS" if all_ok else "FAIL",
        "suites": {
            "routing": routing,
            "rag_retrieval": rag,
            "guardrails": guard,
        },
    }

    if args.write_report:
        rep_dir = ROOT / "evals" / "reports"
        rep_dir.mkdir(parents=True, exist_ok=True)
        (rep_dir / "latest-eval-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        md = [
            f"# Abeta-dev AI-DLC Evaluation Scorecard (`{reg['hub_version']}`)",
            "",
            f"- **Overall Status**: **`{report['status']}`**",
            f"- **Routing Evals**: `{routing['passed']}/{routing['total']}` (`{routing['pass_rate']*100:.1f}%`, gate `>= {routing['threshold']*100:.0f}%`)",
            f"- **RAG Retrieval Evals**: `{rag['passed']}/{rag['total']}` — Recall@5 `{rag['recall_at_5']*100:.1f}%` (gate `>= 95%`), MRR `{rag['mrr']:.3f}` (gate `>= 0.850`)",
            f"- **Guardrail Adversarial Evals**: `{guard['passed']}/{guard['total']}` (`{guard['pass_rate']*100:.1f}%`, gate `100%`)",
            "",
        ]
        (rep_dir / "latest-eval-report.md").write_text("\n".join(md), encoding="utf-8")

    print(
        f"AI-DLC EVALS [{report['status']}]: "
        f"Routing={routing['passed']}/{routing['total']} ({routing['pass_rate']*100:.1f}%) | "
        f"RAG Recall@5={rag['recall_at_5']*100:.1f}% MRR={rag['mrr']:.3f} | "
        f"Guardrails={guard['passed']}/{guard['total']} ({guard['pass_rate']*100:.1f}%)"
    )
    if not all_ok:
        for name, suite in report["suites"].items():
            for d in suite["details"]:
                if not d["passed"]:
                    print(f"  FAIL [{name}] {d}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
