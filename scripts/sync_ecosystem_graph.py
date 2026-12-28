#!/usr/bin/env python3
"""
Abeta-dev AI-DLC Federated Context Graph, Knowledge Graph & RAG Builder.

Ingests single-source-of-truth artifacts from all 8 active Abeta-dev repositories
(either locally from sibling checkouts via --mode local or over HTTPS from GitHub
raw/Pages endpoints via --mode remote) and deterministically generates:
  - graph/ecosystem-context-graph.json  (typed nodes, cross-repo edges & symbol index)
  - graph/ecosystem-knowledge-report.md (human + LLM architectural hub report)
  - graph/rag-chunks.jsonl              (embedding-ready cross-repo RAG corpus)
  - llms.txt & docs/llms.txt            (byte-for-byte identical ecosystem router)
  - llms-full.txt                       (comprehensive multi-repo agent index)

100% local-path-agnostic: zero /Users/, /home/, or C:\\Users\\ strings are ever emitted.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tarfile
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "registry" / "repos.json"
CONTRACTS_DIR = ROOT / "contracts"
GRAPH_DIR = ROOT / "graph"

CODEGRAPH_SYMBOL_RX = re.compile(r"`([^`]+)`\s*\(`([^`:]+):(\d+)`\)")
GO_EXPORT_RX = re.compile(
    r"^(?:type\s+([A-Z][A-Za-z0-9_]*)\b|func\s+(?:\([^)]+\)\s+)?([A-Z][A-Za-z0-9_]*)\s*\(|const\s+([A-Z][A-Za-z0-9_]*)\b|var\s+([A-Z][A-Za-z0-9_]*)\b)"
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def fetch_text(repo: dict[str, Any], rel_path: str, mode: str) -> str | None:
    if mode in ("local", "auto"):
        local_dir = (ROOT / repo["local_rel_path"]).resolve()
        candidate = local_dir / rel_path
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8", errors="ignore")
        if mode == "local":
            return None
    raw_url = f"https://raw.githubusercontent.com/{repo['repo']}/main/{rel_path}"
    req = urllib.request.Request(raw_url, headers={"User-Agent": "abeta-aidlc-sync/0.6.11"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return None


def extract_symbols_from_codegraph_md(repo_id: str, repo_slug: str, md_text: str) -> list[dict[str, Any]]:
    symbols: list[dict[str, Any]] = []
    current_pkg = ""
    for line in md_text.splitlines():
        pkg_m = re.match(r"^###\s+`([^`]+)`", line)
        if pkg_m:
            current_pkg = pkg_m.group(1)
            continue
        for name, fpath, lineno in CODEGRAPH_SYMBOL_RX.findall(line):
            symbols.append(
                {
                    "id": f"{repo_id}:{current_pkg}:{name}",
                    "repo": repo_id,
                    "package": current_pkg or Path(fpath).parent.as_posix(),
                    "name": name,
                    "file": fpath,
                    "line": int(lineno),
                    "url": f"https://github.com/{repo_slug}/blob/main/{fpath}#L{lineno}",
                }
            )
    return symbols


def extract_symbols_from_kmp_json(repo_id: str, repo_slug: str, raw_json: str) -> list[dict[str, Any]]:
    data = json.loads(raw_json)
    sym_container = data.get("symbols", data) if isinstance(data, dict) else data
    items: list[dict[str, Any]] = []
    if isinstance(sym_container, dict):
        for lang_list in sym_container.values():
            if isinstance(lang_list, list):
                items.extend(x for x in lang_list if isinstance(x, dict))
    elif isinstance(sym_container, list):
        items = [x for x in sym_container if isinstance(x, dict)]

    symbols: list[dict[str, Any]] = []
    for item in items:
        name = str(item.get("name") or item.get("symbol") or "").strip()
        fpath = str(item.get("file") or item.get("path") or "").strip()
        lineno = int(item.get("line") or 1)
        pkg = str(item.get("module") or item.get("package") or (Path(fpath).parts[0] if fpath else "kmp"))
        if not name or not fpath:
            continue
        symbols.append(
            {
                "id": f"{repo_id}:{pkg}:{name}",
                "repo": repo_id,
                "package": pkg,
                "name": name,
                "file": fpath,
                "line": lineno,
                "url": f"https://github.com/{repo_slug}/blob/main/{fpath}#L{lineno}",
            }
        )
    return symbols


def extract_symbols_from_react_context_graph(repo_id: str, repo_slug: str, raw_json: str) -> list[dict[str, Any]]:
    data = json.loads(raw_json)
    symbols: list[dict[str, Any]] = []
    nodes = data.get("nodes", [])
    if isinstance(nodes, dict):
        nodes = list(nodes.values())
    for n in nodes:
        if not isinstance(n, dict) or n.get("type") != "Symbol":
            continue
        name = str(n.get("name") or "").strip()
        pkg = str(n.get("importPath") or n.get("package") or "@abeta.dev/react-libs")
        pkg_dir = str(n.get("package") or "@abeta.dev/ui").split("/")[-1]
        fpath = str(n.get("file") or f"packages/{pkg_dir}/src/index.ts")
        if not name:
            continue
        symbols.append(
            {
                "id": f"{repo_id}:{pkg}:{name}",
                "repo": repo_id,
                "package": pkg,
                "name": name,
                "file": fpath,
                "line": int(n.get("line") or 1),
                "url": f"https://github.com/{repo_slug}/blob/main/{fpath}",
            }
        )
    return symbols


def _extract_go_symbols_from_text(
    repo_id: str, repo_slug: str, rel: str, text: str
) -> list[dict[str, Any]]:
    symbols: list[dict[str, Any]] = []
    pkg = PurePosixPath(rel).parent.as_posix()
    for idx, line in enumerate(text.splitlines(), start=1):
        m = GO_EXPORT_RX.match(line)
        if not m:
            continue
        name = next((g for g in m.groups() if g), "")
        if not name:
            continue
        symbols.append(
            {
                "id": f"{repo_id}:{pkg}:{name}",
                "repo": repo_id,
                "package": pkg,
                "name": name,
                "file": rel,
                "line": idx,
                "url": f"https://github.com/{repo_slug}/blob/main/{rel}#L{idx}",
            }
        )
    return symbols


def extract_go_ast_fallback(repo: dict[str, Any], mode: str) -> list[dict[str, Any]]:
    repo_id = repo["id"]
    repo_slug = repo["repo"]
    if mode in ("local", "auto"):
        local_dir = (ROOT / repo["local_rel_path"]).resolve()
        if local_dir.is_dir():
            symbols: list[dict[str, Any]] = []
            for go_file in sorted(local_dir.rglob("*.go")):
                rel = go_file.relative_to(local_dir).as_posix()
                if rel.endswith("_test.go") or ".git/" in rel or "vendor/" in rel:
                    continue
                text = go_file.read_text(encoding="utf-8", errors="ignore")
                symbols.extend(_extract_go_symbols_from_text(repo_id, repo_slug, rel, text))
            return symbols
        if mode == "local":
            return []

    tar_url = f"https://codeload.github.com/{repo_slug}/tar.gz/refs/heads/main"
    req = urllib.request.Request(tar_url, headers={"User-Agent": "abeta-aidlc-sync/0.6.11"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw_bytes = resp.read()
    except Exception:
        return []

    symbols = []
    with tarfile.open(fileobj=io.BytesIO(raw_bytes), mode="r:gz") as tf:
        members = sorted(
            (m for m in tf.getmembers() if m.isfile()),
            key=lambda m: m.name,
        )
        for member in members:
            parts = PurePosixPath(member.name).parts
            if len(parts) < 2:
                continue
            rel = "/".join(parts[1:])
            if not rel.endswith(".go") or rel.endswith("_test.go") or ".git/" in rel or "vendor/" in rel:
                continue
            fh = tf.extractfile(member)
            if fh is None:
                continue
            text = fh.read().decode("utf-8", errors="ignore")
            symbols.extend(_extract_go_symbols_from_text(repo_id, repo_slug, rel, text))
    return symbols


def build_federated_artifacts(mode: str) -> tuple[dict[str, Any], list[dict[str, Any]], str, str, str]:
    reg = load_json(REGISTRY_PATH)
    repos: list[dict[str, Any]] = reg["repositories"]
    bridges: list[dict[str, Any]] = reg["cross_repo_bridges"]

    contracts: list[dict[str, Any]] = []
    for cf in sorted(CONTRACTS_DIR.glob("*.json")):
        contracts.append(load_json(cf))

    all_symbols: list[dict[str, Any]] = []
    rag_chunks: list[dict[str, Any]] = []
    repo_summaries: list[dict[str, Any]] = []
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    for repo in repos:
        rid = repo["id"]
        slug = repo["repo"]
        ver = repo["version"]
        artifacts = repo.get("artifacts", {})

        repo_symbols: list[dict[str, Any]] = []
        if "codegraph_md" in artifacts:
            txt = fetch_text(repo, artifacts["codegraph_md"], mode)
            if txt:
                repo_symbols = extract_symbols_from_codegraph_md(rid, slug, txt)
        elif "codegraph_symbols_json" in artifacts:
            txt = fetch_text(repo, artifacts["codegraph_symbols_json"], mode)
            if txt:
                repo_symbols = extract_symbols_from_kmp_json(rid, slug, txt)
        elif "context_graph_json" in artifacts:
            txt = fetch_text(repo, artifacts["context_graph_json"], mode)
            if txt:
                repo_symbols = extract_symbols_from_react_context_graph(rid, slug, txt)

        if not repo_symbols and repo["stack"] == "go":
            repo_symbols = extract_go_ast_fallback(repo, mode)

        # Deduplicate deterministically by (repo, package, name, file, line)
        seen: set[tuple[str, str, str, str, int]] = set()
        deduped: list[dict[str, Any]] = []
        for s in repo_symbols:
            key = (s["repo"], s["package"], s["name"], s["file"], s["line"])
            if key not in seen:
                seen.add(key)
                deduped.append(s)
        deduped.sort(key=lambda x: (x["package"], x["name"], x["file"], x["line"]))
        all_symbols.extend(deduped)

        llms_txt = fetch_text(repo, artifacts.get("llms_txt", "llms.txt"), mode) or ""

        nodes.append(
            {
                "id": f"repo:{rid}",
                "kind": "repository",
                "label": slug,
                "version": ver,
                "stack": repo["stack"],
                "layer": repo["layer"],
                "module": repo["module"],
                "symbol_count": len(deduped),
                "skills": repo["skills"],
                "domains": repo["domains"],
            }
        )
        for dep in repo.get("depends_on", []):
            edges.append(
                {
                    "source": f"repo:{rid}",
                    "target": f"repo:{dep}",
                    "relation": "depends_on",
                }
            )
        for sk in repo["skills"]:
            nodes.append({"id": f"skill:{sk}", "kind": "skill", "repo": rid, "label": sk})
            edges.append({"source": f"repo:{rid}", "target": f"skill:{sk}", "relation": "provides_skill"})

        # Chunk 1: Repo overview & routing chunk
        rag_chunks.append(
            {
                "id": f"{rid}:overview",
                "repo": rid,
                "version": ver,
                "kind": "repository_overview",
                "title": f"{slug} ({ver}) — Overview & Routing",
                "url": f"https://github.com/{slug}",
                "domains": repo["domains"],
                "skills": repo["skills"],
                "symbols": [s["name"] for s in deduped[:40]],
                "text": f"{slug} {ver} ({repo['module']}, {repo['toolchain']}): {repo['summary']} Skills: {', '.join(repo['skills'])}. Domains: {', '.join(repo['domains'])}.",
            }
        )

        # Chunk 2..N: Group symbols per package for precise high-recall RAG retrieval
        by_pkg: dict[str, list[dict[str, Any]]] = {}
        for s in deduped:
            by_pkg.setdefault(s["package"], []).append(s)
        for pkg, syms in sorted(by_pkg.items()):
            sym_names = [x["name"] for x in syms]
            coords = [f"{x['name']} ({x['file']}:{x['line']})" for x in syms[:60]]
            rag_chunks.append(
                {
                    "id": f"{rid}:pkg:{pkg}",
                    "repo": rid,
                    "version": ver,
                    "kind": "package_symbols",
                    "title": f"{slug} :: {pkg} ({len(syms)} symbols)",
                    "url": f"https://github.com/{slug}",
                    "domains": repo["domains"],
                    "skills": repo["skills"],
                    "symbols": sym_names,
                    "text": f"Repository {slug} ({ver}) package/module {pkg} exports {len(syms)} symbols: "
                    + ", ".join(coords),
                }
            )

        # Chunk from llms.txt headings for semantic guidance
        if llms_txt:
            excerpt = "\n".join(llms_txt.splitlines()[:45])
            rag_chunks.append(
                {
                    "id": f"{rid}:llms",
                    "repo": rid,
                    "version": ver,
                    "kind": "llms_guide",
                    "title": f"{slug} ({ver}) — llms.txt Quickstart",
                    "url": f"https://github.com/{slug}/blob/main/llms.txt",
                    "domains": repo["domains"],
                    "skills": repo["skills"],
                    "symbols": [],
                    "text": excerpt,
                }
            )

        repo_summaries.append(
            {
                "id": rid,
                "repo": slug,
                "version": ver,
                "stack": repo["stack"],
                "layer": repo["layer"],
                "module": repo["module"],
                "symbols_indexed": len(deduped),
                "packages_indexed": len(by_pkg),
                "skills_count": len(repo["skills"]),
                "pages_url": artifacts.get("pages_url", f"https://github.com/{slug}"),
            }
        )

    # Wire contracts as first-class graph nodes & RAG chunks
    for c in contracts:
        cid = c["contract_id"]
        nodes.append({"id": f"contract:{cid}", "kind": "wire_contract", "label": cid, "version": c["version"]})
        for impl_repo in c.get("implementations", {}):
            edges.append({"source": f"repo:{impl_repo}", "target": f"contract:{cid}", "relation": "implements_contract"})
        contract_syms: list[str] = []
        for list_key in ("transports", "platforms", "tds_sections", "modes", "error_codes"):
            contract_syms.extend(str(v) for v in c.get(list_key, []))
        raw_headers = c.get("headers")
        if isinstance(raw_headers, dict):
            for hv in raw_headers.values():
                if isinstance(hv, str):
                    contract_syms.append(hv)
                elif isinstance(hv, list):
                    contract_syms.extend(str(x) for x in hv)
        rag_chunks.append(
            {
                "id": f"contract:{cid}",
                "repo": "abeta-aidlc",
                "version": reg["hub_version"],
                "kind": "wire_contract",
                "title": f"Canonical Cross-Repo Contract: {cid}",
                "url": f"https://github.com/{reg['hub_repo']}/blob/main/contracts/{cid}.json",
                "domains": ["contract", "wire-parity", cid],
                "skills": ["abeta-ecosystem"],
                "symbols": contract_syms,
                "text": json.dumps(c, sort_keys=True),
            }
        )

    for b in bridges:
        edges.append(
            {
                "source": f"repo:{b['from']}",
                "target": f"repo:{b['to']}",
                "relation": b["kind"],
                "contract": b["contract"],
                "description": b["description"],
            }
        )

    hub_skills: list[str] = reg.get("hub_skills", ["abeta-ecosystem"])
    for hsk in hub_skills:
        nodes.append({"id": f"skill:{hsk}", "kind": "hub_skill", "repo": "abeta-aidlc", "label": hsk})
        sk_file = ROOT / "skills" / hsk / "SKILL.md"
        if sk_file.is_file():
            sk_text = sk_file.read_text(encoding="utf-8", errors="ignore")
            rag_chunks.append(
                {
                    "id": f"hub-skill:{hsk}",
                    "repo": "abeta-aidlc",
                    "version": reg["hub_version"],
                    "kind": "hub_skill",
                    "title": f"Abeta-dev AI-DLC Skill: {hsk}",
                    "url": f"https://github.com/{reg['hub_repo']}/blob/main/skills/{hsk}/SKILL.md",
                    "domains": ["aidlc", "skill", hsk],
                    "skills": [hsk],
                    "symbols": [],
                    "text": sk_text[:1200],
                }
            )

    graph_doc = {
        "schema_version": reg["schema_version"],
        "hub_repo": reg["hub_repo"],
        "hub_version": reg["hub_version"],
        "grounding_order": reg["grounding_order"],
        "hub_skills": hub_skills,
        "supported_ides": reg.get("supported_ides", []),
        "stats": {
            "repositories": len(repos),
            "total_symbols": len(all_symbols),
            "total_skills": sum(len(r["skills"]) for r in repos) + len(hub_skills),
            "hub_skills": len(hub_skills),
            "supported_ides": len(reg.get("supported_ides", [])),
            "wire_contracts": len(contracts),
            "cross_repo_bridges": len(bridges),
            "rag_chunks": len(rag_chunks),
            "graph_nodes": len(nodes),
            "graph_edges": len(edges),
        },
        "repositories": repo_summaries,
        "nodes": nodes,
        "edges": edges,
        "symbols": all_symbols,
    }

    # Build Knowledge Report markdown
    report_lines = [
        f"# Abeta-dev Federated Ecosystem Knowledge Report (`{reg['hub_version']}`)",
        "",
        "Deterministic, 100% local-path-agnostic cross-repository Context Graph & Knowledge Graph spanning all **8 active `Abeta-dev` open-source repositories**.",
        "",
        "## 1. Ecosystem Graph Summary",
        "",
        "| Metric | Measured Value |",
        "| :--- | ---: |",
        f"| **Active Repositories Federated** | `{graph_doc['stats']['repositories']}` |",
        f"| **Indexed Exported Symbols (`file:line`)** | `{graph_doc['stats']['total_symbols']}` |",
        f"| **Portable Agent Skills (`SKILL.md`)** | `{graph_doc['stats']['total_skills']}` |",
        f"| **Canonical Cross-Repo Wire Contracts** | `{graph_doc['stats']['wire_contracts']}` |",
        f"| **Cross-Repo Architectural Bridges** | `{graph_doc['stats']['cross_repo_bridges']}` |",
        f"| **Embedding-Ready RAG Chunks** | `{graph_doc['stats']['rag_chunks']}` |",
        "",
        "## 2. Repository Matrix & Symbol Coverage",
        "",
        "| Repository | Version | Stack / Layer | Symbols | Packages | Skills | Portal / Docs |",
        "| :--- | :---: | :--- | ---: | ---: | ---: | :--- |",
    ]
    for rs in repo_summaries:
        report_lines.append(
            f"| [`{rs['repo']}`](https://github.com/{rs['repo']}) | **`{rs['version']}`** | `{rs['stack']}` (`{rs['layer']}`) | `{rs['symbols_indexed']}` | `{rs['packages_indexed']}` | `{rs['skills_count']}` | {rs['pages_url']} |"
        )
    report_lines += [
        "",
        "## 3. Cross-Repo Architectural & Wire-Contract Bridges",
        "",
        "| From | To | Contract | Kind | Seam Description |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for b in bridges:
        report_lines.append(
            f"| `{b['from']}` | `{b['to']}` | `{b['contract']}` | `{b['kind']}` | {b['description']} |"
        )
    knowledge_report = "\n".join(report_lines) + "\n"

    # Build unified llms.txt & llms-full.txt
    llms_lines = [
        f"# Abeta-dev AI-DLC Ecosystem Control Plane ({reg['hub_repo']}@{reg['hub_version']})",
        "",
        "> Single federated entrypoint for AI coding agents (Codex, Claude Code, Antigravity & Gemini CLI, Cursor, Windsurf, GitHub Copilot, JetBrains Junie, OpenCode) spanning all 8 active Abeta-dev repositories (Go 1.26, Indian FinTech, Push/Outbox/PDF, SDUI BFF, Layout Engine, React 19, Kotlin Multiplatform/Compose, and LGTM Observability).",
        "",
        "## Mandatory 6-Step Grounding Order",
    ]
    for idx, step in enumerate(reg["grounding_order"], start=1):
        llms_lines.append(f"{idx}. {step}")
    llms_lines += [
        "",
        "## Active Ecosystem Repositories",
    ]
    for r in repos:
        llms_lines.append(
            f"- **{r['repo']}** (`{r['version']}`, `{r['module']}`): {r['summary']}"
        )
    llms_lines += [
        "",
        "## Federated Artifacts, Harness & Evals",
        f"- Context Graph JSON (`{graph_doc['stats']['total_symbols']}` symbols): `graph/ecosystem-context-graph.json`",
        f"- RAG Corpus JSONL (`{graph_doc['stats']['rag_chunks']}` chunks): `graph/rag-chunks.jsonl`",
        "- Knowledge Report: `graph/ecosystem-knowledge-report.md`",
        "- Canonical Wire Contracts: " + ", ".join(f"`contracts/{c['contract_id']}.json`" for c in contracts),
        "- Cross-Repo Wire-Parity Harness: `python3 ./harness/wire_parity_check.py`",
        "- Cross-Repo Docs Version-Drift Guard: `python3 ./harness/check_docs_drift.py` (lessons register: `docs/LESSONS_LEARNED.md`)",
        "- AI-DLC Evaluation Suite: `python3 ./evals/run_evals.py`",
        "- Federated Stdio MCP Server: `python3 ./mcp/server.py`",
        f"- Master Orchestrator & AI-DLC Skills ({len(hub_skills)}): " + ", ".join(f"`skills/{sk}/SKILL.md`" for sk in hub_skills),
        "- Multi-IDE & Multi-Agent Configs (8): Codex (`.codex/config.toml`), Claude Code (`.mcp.json`, `.claude/`), Gemini/Antigravity (`.gemini/settings.json`, `.agent/`), Cursor (`.cursor/`), Windsurf (`.windsurfrules`), VS Code/Copilot (`.vscode/mcp.json`, `.github/agents/`), JetBrains Junie (`.junie/guidelines.md`), OpenCode (`opencode.json`)",
        "- Setup Guide & Installer: `docs/IDE_AND_AI_SETUP.md` · `./scripts/install_skills.sh`",
    ]
    llms_txt_out = "\n".join(llms_lines) + "\n"

    llms_full_lines = llms_lines + [
        "",
        "## Cross-Repo Architectural Bridges",
    ]
    for b in bridges:
        llms_full_lines.append(f"- `{b['from']}` -> `{b['to']}` (`{b['contract']}` / `{b['kind']}`): {b['description']}")
    llms_full_lines += [
        "",
        "## Canonical Wire Contracts Summary",
    ]
    for c in contracts:
        llms_full_lines.append(f"### `{c['contract_id']}` (v{c['version']})")
        llms_full_lines.append("```json")
        llms_full_lines.append(json.dumps(c, indent=2))
        llms_full_lines.append("```")
    llms_full_out = "\n".join(llms_full_lines) + "\n"

    return graph_doc, rag_chunks, knowledge_report, llms_txt_out, llms_full_out


def verify_no_local_path_leaks(payloads: dict[str, str]) -> None:
    rx = re.compile(r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|C:[\\/]Users[\\/]|~/Documents|~/Downloads)")
    for name, content in payloads.items():
        m = rx.search(content)
        if m:
            raise RuntimeError(f"Local path leak detected in generated {name}: {m.group(0)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build or check Abeta-dev federated Context Graph & RAG corpus.")
    parser.add_argument("--mode", choices=["local", "remote", "auto"], default="auto")
    parser.add_argument("--check", action="store_true", help="Fail if committed artifacts differ from freshly built outputs.")
    args = parser.parse_args()

    graph_doc, rag_chunks, report_md, llms_txt, llms_full = build_federated_artifacts(args.mode)

    graph_json = json.dumps(graph_doc, indent=2, ensure_ascii=False) + "\n"
    rag_jsonl = "\n".join(json.dumps(c, ensure_ascii=False) for c in rag_chunks) + "\n"

    outputs = {
        "graph/ecosystem-context-graph.json": graph_json,
        "graph/ecosystem-knowledge-report.md": report_md,
        "graph/rag-chunks.jsonl": rag_jsonl,
        "llms.txt": llms_txt,
        "docs/llms.txt": llms_txt,
        "llms-full.txt": llms_full,
    }
    verify_no_local_path_leaks(outputs)

    if args.check:
        drifted = []
        for rel, expected in outputs.items():
            target = ROOT / rel
            if not target.exists() or target.read_text(encoding="utf-8") != expected:
                drifted.append(rel)
        if drifted:
            print(f"FAIL: Federated artifacts drifted: {', '.join(drifted)}", file=sys.stderr)
            return 1
        print(
            f"PASS: Federated Context Graph fresh ({graph_doc['stats']['repositories']} repos, "
            f"{graph_doc['stats']['total_symbols']} symbols, {graph_doc['stats']['rag_chunks']} RAG chunks, 0 path leaks)."
        )
        return 0

    for rel, content in outputs.items():
        target = ROOT / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    print(
        f"BUILT: {graph_doc['stats']['repositories']} repos | "
        f"{graph_doc['stats']['total_symbols']} symbols | "
        f"{graph_doc['stats']['rag_chunks']} RAG chunks | "
        f"{graph_doc['stats']['graph_nodes']} nodes | "
        f"{graph_doc['stats']['graph_edges']} edges | 0 local-path leaks"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
