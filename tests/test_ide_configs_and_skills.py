#!/usr/bin/env python3
"""Automated validation tests for all 11 portable AI-DLC skills and all 8 AI IDE/CLI configs."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestSkillsAndMultiIDEConfigs(unittest.TestCase):
    def test_all_hub_skills_have_valid_frontmatter(self) -> None:
        expected = {
            "abeta-ecosystem",
            "abeta-aidlc-grounding",
            "abeta-aidlc-wire-parity",
            "abeta-aidlc-evals-harness",
            "abeta-aidlc-release-protocol",
            "abeta-aidlc-push-fullstack",
            "abeta-ruthless-pr-review",
            "abeta-review-addon-go",
            "abeta-review-addon-kotlin-kmp",
            "abeta-review-addon-react-ts",
            "abeta-review-addon-observability",
        }
        found = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
        self.assertEqual(found, expected)

        for name in sorted(expected):
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), f"{name}: missing YAML frontmatter start")
            fm_match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
            self.assertIsNotNone(fm_match, f"{name}: unclosed YAML frontmatter")
            fm = fm_match.group(1) if fm_match else ""
            self.assertIn(f"name: {name}", fm)
            self.assertIn("description:", fm)

    def test_codex_toml_config_valid(self) -> None:
        raw = (ROOT / ".codex" / "config.toml").read_text(encoding="utf-8")
        parsed = tomllib.loads(raw)
        self.assertIn("mcp_servers", parsed)
        self.assertIn("abeta_aidlc", parsed["mcp_servers"])
        self.assertEqual(parsed["mcp_servers"]["abeta_aidlc"]["command"], "python3")
        self.assertEqual(parsed["mcp_servers"]["abeta_aidlc"]["args"], ["./mcp/server.py"])

    def test_all_json_ide_and_mcp_configs_valid(self) -> None:
        json_configs = [
            (".mcp.json", ("mcpServers", "abeta-aidlc")),
            (".claude/settings.json", ("enableAllProjectMcpServers",)),
            (".gemini/settings.json", ("mcpServers", "abeta-aidlc")),
            (".cursor/mcp.json", ("mcpServers", "abeta-aidlc")),
            (".vscode/mcp.json", ("servers", "abeta-aidlc")),
            ("opencode.json", ("mcp", "abeta-aidlc")),
        ]
        for rel, key_path in json_configs:
            data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            cur = data
            for k in key_path:
                self.assertIn(k, cur, f"{rel} missing key {k}")
                cur = cur[k]

    def test_all_ide_instruction_and_agent_files_exist_nonempty(self) -> None:
        required_files = [
            "AGENTS.md",
            "CLAUDE.md",
            "GEMINI.md",
            ".codex/AGENTS.md",
            ".claude/commands/aidlc-check.md",
            ".claude/commands/aidlc-route.md",
            ".agent/workflows/aidlc-verify.md",
            ".cursor/rules/00-abeta-aidlc-core.mdc",
            ".windsurfrules",
            ".github/copilot-instructions.md",
            ".github/instructions/aidlc-guardrails.instructions.md",
            ".github/agents/aidlc-architect.agent.md",
            ".github/agents/aidlc-evaluator.agent.md",
            ".github/agents/ruthless-pr-reviewer.agent.md",
            ".junie/guidelines.md",
            "docs/IDE_AND_AI_SETUP.md",
            "docs/LINTER_STANDARDS.md",
            "harness/ruthless_pr_audit.py",
            "harness/ruthless_security_rules.py",
            "harness/ruthless_ai_review.py",
            "harness/check_pr_review_gate.py",
            "harness/check_docs_drift.py",
            "docs/LESSONS_LEARNED.md",
            "scripts/install_skills.sh",
        ]
        for rel in required_files:
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing IDE/agent file: {rel}")
            self.assertGreater(p.stat().st_size, 50, f"Empty IDE/agent file: {rel}")

    def test_install_skills_script_copy_symlink_and_invalid_mode(self) -> None:
        script = str(ROOT / "scripts" / "install_skills.sh")
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "HOME": tmp}
            res_copy = subprocess.run(
                ["bash", script, "all", "--copy"],
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Done.", res_copy.stdout)
            for rel_dir in [
                ".codex/skills",
                ".claude/skills",
                ".gemini/skills",
                ".gemini/config/skills",
                ".cursor/skills",
            ]:
                installed = sorted(p.parent.name for p in (Path(tmp) / rel_dir).glob("*/SKILL.md"))
                self.assertEqual(len(installed), 11, f"Expected 11 skills in {rel_dir}, got {installed}")

            res_link = subprocess.run(
                ["bash", script, "codex", "--symlink"],
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("abeta-ecosystem", res_link.stdout)
            self.assertTrue((Path(tmp) / ".codex" / "skills" / "abeta-ecosystem").is_symlink())

            res_bad = subprocess.run(
                ["bash", script, "codex", "--bogus"],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_bad.returncode, 0)

    def test_portal_relative_links_are_published_by_pages_workflow(self) -> None:
        """Every `./...` link in the portal must be a file that pages.yml copies into _site/."""
        workflow = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
        # (source glob or dir, destination under _site/, is_dir_copy)
        copies: list[tuple[str, str, bool]] = []
        for m in re.finditer(r"^\s*cp\s+(-R\s+)?(\S+)\s+_site/(\S*)\s*$", workflow, re.MULTILINE):
            copies.append((m.group(2), m.group(3), bool(m.group(1)) or m.group(3).endswith("/")))
        self.assertTrue(copies, "no `cp ... _site/...` lines found in pages.yml")

        def published(rel: str) -> bool:
            for src, dest, is_dir in copies:
                if not is_dir:
                    if dest == rel and (ROOT / src).is_file():
                        return True
                    continue
                dest_dir = dest.rstrip("/") + "/"
                if not rel.startswith(dest_dir):
                    continue
                name = rel[len(dest_dir):]
                src_path = src[:-2] if src.endswith("/.") else src
                if "*" in src_path:
                    if any(m.relative_to(ROOT).as_posix() == f"{Path(src_path).parent.as_posix()}/{name}" for m in ROOT.glob(src_path)):
                        return True
                elif (ROOT / src_path / name).is_file():
                    return True
            return False

        html = (ROOT / "docs" / "site" / "index.html").read_text(encoding="utf-8")
        links = sorted(set(re.findall(r'href="\./([^"#?]+)', html)))
        self.assertTrue(links)
        missing = [link for link in links if not published(link)]
        self.assertEqual(missing, [], "portal links that 404 on GitHub Pages (not copied by pages.yml)")

    def test_github_actions_workflows_hardened(self) -> None:
        expected_workflows = {
            "ci.yml",
            "pages.yml",
            "nightly-sync.yml",
            "release.yml",
            "reusable-hygiene-gate.yml",
            "reusable-wire-parity.yml",
            "reusable-ruthless-pr-review.yml",
            "reusable-ruthless-ai-review.yml",
            "reusable-pr-review-gate.yml",
            "codeql.yml",
            "scorecard.yml",
        }
        wf_dir = ROOT / ".github" / "workflows"
        found = {p.name for p in wf_dir.glob("*.yml")}
        self.assertEqual(found, expected_workflows)
        for name in sorted(expected_workflows):
            text = (wf_dir / name).read_text(encoding="utf-8")
            self.assertIn("permissions:", text, f"{name} missing explicit permissions")
            self.assertIn("FORCE_JAVASCRIPT_ACTIONS_TO_NODE24: true", text, f"{name} missing Node 24 env")
            self.assertIn("persist-credentials: false", text, f"{name} missing persist-credentials: false")
            self.assertIn("timeout-minutes:", text, f"{name} missing timeout-minutes")
            for match in re.finditer(r"^\s*-?\s*uses:\s*([^\s#]+)", text, re.M):
                ref = match.group(1)
                self.assertRegex(
                    ref,
                    r"@[0-9a-f]{40}$",
                    f"{name}: GitHub Action '{ref}' must be pinned to a 40-char commit SHA",
                )

        pr_review_wf = (wf_dir / "reusable-ruthless-pr-review.yml").read_text(encoding="utf-8")
        self.assertNotIn("git fetch --no-tags --depth=50 origin main", pr_review_wf)
        self.assertIn("github.base_ref", pr_review_wf)
        self.assertIn("inputs.base_ref", pr_review_wf)

    def test_dependabot_and_security_policy(self) -> None:
        dep = (ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8")
        self.assertIn('package-ecosystem: "github-actions"', dep)
        self.assertIn('interval: "weekly"', dep)

        sec = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
        self.assertIn("| `0.6.x` | Yes | **Active / Current**", sec)
        self.assertIn("| `0.5.x` | Yes | Maintenance |", sec)

    def test_ecosystem_skills_versions_match_registry(self) -> None:
        reg = json.loads((ROOT / "registry" / "repos.json").read_text(encoding="utf-8"))
        eco = (ROOT / "skills" / "abeta-ecosystem" / "SKILL.md").read_text(encoding="utf-8")
        push = (ROOT / "skills" / "abeta-aidlc-push-fullstack" / "SKILL.md").read_text(encoding="utf-8")
        react_addon = (ROOT / "skills" / "abeta-review-addon-react-ts" / "SKILL.md").read_text(encoding="utf-8")

        for repo in reg["repositories"]:
            rid = repo["id"]
            ver = repo["version"]
            self.assertIn(f"{rid} {ver}", eco, f"abeta-ecosystem frontmatter missing {rid} {ver}")
            self.assertRegex(
                eco,
                rf"\|[^\n]*{re.escape(rid)}[^\n]*\|\s*`{re.escape(ver)}`\s*\|",
                f"abeta-ecosystem table missing {rid} at {ver}",
            )

        by_id = {r["id"]: r["version"] for r in reg["repositories"]}
        self.assertIn(f"go-app-kit@{by_id['go-app-kit']}", push)
        self.assertIn(f"sdui-bff@{by_id['sdui-bff']}", push)
        self.assertIn(f"@abeta.dev/push@{by_id['react-libs'].lstrip('v')}", push)
        self.assertIn(f"kmp :push@{by_id['kmp'].lstrip('v')}", push)
        self.assertIn("@abeta.dev/core", react_addon)


if __name__ == "__main__":
    unittest.main()
