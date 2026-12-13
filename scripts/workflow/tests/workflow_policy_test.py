#!/usr/bin/env python3
"""The workflow stays wired together for Claude Code and Codex."""

import os
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[3]
SKILLS = (
    "develop-just-spent",
    "plan-just-spent-work-package",
    "plan-just-spent-major-milestone",
    "review-verify-merge-pr",
    "audit-just-spent-ui",
    "write-just-spent-product-copy",
)
AGENTS = ("work-package-planner", "major-milestone-planner", "pr-reviewer")
DOCUMENTS = (
    "AGENTS.md",
    "CLAUDE.md",
    "docs/workflow/AGENT_MODEL_ROUTING.md",
    "docs/workflow/DEVELOPMENT_WORKFLOW.md",
    "docs/workflow/MIGRATION_FROM_OPENKEYBOARD.md",
    "docs/plans/MODULARIZATION_PLAN.md",
    "docs/plans/WORK_QUEUE.md",
    ".github/pull_request_template.md",
)
REPO_PATH = re.compile(
    r"`((?:\./)?(?:docs/(?:workflow|plans)|scripts/(?:workflow|architecture)"
    r"|\.claude/(?:skills|agents)|\.githooks)/[A-Za-z0-9_./-]+)`"
)


def claude_documents():
    return [p for p in (ROOT / ".claude").glob("*/**/*.md")
            if "worktrees" not in p.relative_to(ROOT).parts]


def frontmatter(path):
    text = path.read_text()
    assert text.startswith("---\n"), path
    block = text[4:text.index("\n---\n", 4)]
    return dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)


class WorkflowPolicyTests(unittest.TestCase):
    def test_documents_exist(self):
        for name in DOCUMENTS:
            self.assertTrue((ROOT / name).is_file(), name)

    def test_claude_loads_the_policy(self):
        self.assertIn("@AGENTS.md", (ROOT / "CLAUDE.md").read_text())

    def test_skills(self):
        for name in SKILLS:
            meta = frontmatter(ROOT / ".claude/skills" / name / "SKILL.md")
            self.assertEqual(meta["name"], name)
            self.assertTrue(meta["description"])

    def test_agents_cannot_edit(self):
        for name in AGENTS:
            meta = frontmatter(ROOT / ".claude/agents" / f"{name}.md")
            self.assertEqual(meta["name"], name)
            tools = {t.strip() for t in meta["tools"].split(",")}
            self.assertFalse(tools & {"Edit", "Write", "NotebookEdit", "Agent"}, name)

    def test_codex_shares_the_skills(self):
        for name in SKILLS:
            link = ROOT / ".agents/skills" / name
            self.assertTrue(link.is_symlink(), name)
            self.assertEqual(os.readlink(link), f"../../.claude/skills/{name}")
            self.assertTrue((link / "SKILL.md").is_file(), name)

    def test_codex_agents_are_read_only_wrappers(self):
        for name in AGENTS:
            text = (ROOT / ".codex/agents" / f"{name}.toml").read_text()
            self.assertIn(f'name = "{name}"', text)
            self.assertIn('sandbox_mode = "read-only"', text)
            self.assertIn(f".claude/agents/{name}.md", text)

    def test_policy_points_codex_to_the_repository_map(self):
        self.assertIn("`CLAUDE.md`", (ROOT / "AGENTS.md").read_text())
        self.assertIn(".agents/skills", (ROOT / "AGENTS.md").read_text())

    def test_local_session_worktrees_are_not_scanned(self):
        scratch = ROOT / ".claude/worktrees/_policy_probe/x.md"
        scratch.parent.mkdir(parents=True)
        try:
            scratch.write_text("OpenKeyboard\n")
            self.assertNotIn(scratch, claude_documents())
        finally:
            scratch.unlink()
            scratch.parent.rmdir()

    def test_hooks_are_executable(self):
        for name in ("pre-commit", "pre-push"):
            self.assertTrue(os.access(ROOT / ".githooks" / name, os.X_OK), name)

    def test_referenced_repository_paths_exist(self):
        sources = [ROOT / d for d in DOCUMENTS if "plans" not in d]
        sources += claude_documents()
        for source in sources:
            for reference in REPO_PATH.findall(source.read_text()):
                target = ROOT / reference.removeprefix("./")
                self.assertTrue(target.exists(), f"{source.relative_to(ROOT)}: {reference}")

    def test_no_foreign_project_leftovers(self):
        files = claude_documents()
        files += [ROOT / "AGENTS.md", ROOT / ".github/pull_request_template.md"]
        for path in files:
            text = path.read_text()
            for leftover in ("OpenKeyboard", "openkeyboard", "OPEN_KEYBOARD", "gpt-6"):
                self.assertNotIn(leftover, text, f"{path.relative_to(ROOT)}: {leftover}")


if __name__ == "__main__":
    unittest.main()
