#!/usr/bin/env python3
"""Behavior of the git hooks, exercised in temporary repositories."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
# Git hooks export GIT_DIR and GIT_INDEX_FILE; temporary repositories must not inherit them.
CLEAN_ENV = {k: v for k, v in os.environ.items()
             if not k.startswith(("GIT_", "JUST_SPENT_"))}
CLASSIFIER = "scripts/workflow/verification-scope.py"
ALWAYS_DOCS = "print('docs')\n"


def git(repo, *args):
    return subprocess.run(("git", "-C", str(repo), *args), env=CLEAN_ENV, check=True,
                          capture_output=True, text=True).stdout.strip()


class HookCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "repo"
        self.calls = Path(temp.name) / "calls"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "develop")
        git(self.repo, "config", "user.email", "test@example.invalid")
        git(self.repo, "config", "user.name", "Test")
        shutil.copytree(ROOT / ".githooks", self.repo / ".githooks")
        self.write(CLASSIFIER, (ROOT / CLASSIFIER).read_text())
        self.write("scripts/workflow/check.sh",
                   f'#!/usr/bin/env bash\necho "$*" >> "{self.calls}"\n')
        (self.repo / "scripts/workflow/check.sh").chmod(0o755)
        self.commit("base")
        git(self.repo, "checkout", "-q", "-b", "feature/x")

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self, message):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", message)

    def hook(self, name, stdin="", **env):
        return subprocess.run((str(self.repo / ".githooks" / name),), cwd=self.repo,
                              env=CLEAN_ENV | env, input=stdin, capture_output=True, text=True)

    def gate(self):
        return self.calls.read_text().strip() if self.calls.exists() else None


class PreCommitTests(HookCase):
    def staged(self, name, text="x\n"):
        self.write(name, text)
        git(self.repo, "add", name)
        return self.hook("pre-commit")

    def test_blocks_protected_branches(self):
        for branch in ("develop", "main"):
            git(self.repo, "checkout", "-q", "-B", branch)
            self.assertNotEqual(self.hook("pre-commit").returncode, 0, branch)
        self.assertIsNone(self.gate())

    def test_refuses_untracked_and_unstaged_files(self):
        self.write("stray.txt", "x\n")
        self.assertNotEqual(self.hook("pre-commit").returncode, 0)
        self.commit("stray")
        self.write("stray.txt", "changed\n")
        self.assertNotEqual(self.hook("pre-commit").returncode, 0)
        self.assertIsNone(self.gate())

    def test_documentation_runs_hygiene(self):
        self.assertEqual(self.staged("docs/guide.md").returncode, 0)
        self.assertEqual(self.gate(), "--hygiene")

    def test_platform_change_runs_that_platform(self):
        self.assertEqual(self.staged("android/a.kt").returncode, 0)
        self.assertEqual(self.gate(), "--quick --platform android")

    def test_staged_classifier_cannot_narrow_its_own_gate(self):
        self.assertEqual(self.staged(CLASSIFIER, ALWAYS_DOCS).returncode, 0)
        self.assertEqual(self.gate(), "--quick --platform full")


class PrePushTests(HookCase):
    def push(self, oid=None):
        head = git(self.repo, "rev-parse", "HEAD")
        line = f"refs/heads/feature/x {oid or head} refs/heads/feature/x {'0' * 40}\n"
        return self.hook("pre-push", line, JUST_SPENT_BASE_REF="develop")

    def test_refuses_dirty_tree(self):
        self.write("stray.txt", "x\n")
        self.assertNotEqual(self.push().returncode, 0)
        self.assertIsNone(self.gate())

    def test_refuses_a_ref_that_is_not_head(self):
        self.assertNotEqual(self.push("1" * 40).returncode, 0)
        self.assertIsNone(self.gate())

    def test_refuses_commit_id_and_tag_refspecs_that_are_not_head(self):
        self.write("later.txt", "x\n")
        self.commit("later")
        other = git(self.repo, "rev-parse", "HEAD~1")
        for line in (f"{other} {other} refs/heads/x {'0' * 40}\n",
                     f"refs/tags/v1 {other} refs/tags/v1 {'0' * 40}\n"):
            self.assertNotEqual(self.hook("pre-push", line, JUST_SPENT_BASE_REF="develop").returncode, 0)
        self.assertIsNone(self.gate())

    def test_allows_deleting_a_remote_branch(self):
        line = f"(delete) {'0' * 40} refs/heads/old {'1' * 40}\n"
        self.assertEqual(self.hook("pre-push", line, JUST_SPENT_BASE_REF="develop").returncode, 0)

    def test_classifies_the_branch_with_the_base_classifier(self):
        self.write(CLASSIFIER, ALWAYS_DOCS)
        self.commit("weaken the classifier")
        self.assertEqual(self.push().returncode, 0)
        self.assertEqual(self.gate(), "--quick --platform full")


class HookEnvironmentTests(unittest.TestCase):
    def test_gate_tests_leave_the_committing_repository_alone(self):
        with tempfile.TemporaryDirectory() as temp:
            git(temp, "init", "-q")
            index = Path(temp) / ".git/index"
            env = CLEAN_ENV | {"GIT_DIR": f"{temp}/.git", "GIT_INDEX_FILE": str(index),
                               "PYTHONDONTWRITEBYTECODE": "1"}
            tests = sorted(Path(__file__).parent.glob("*.py"))
            tests.append(ROOT / "scripts/architecture/test_depgraph.py")
            for test in tests:
                if test.name != Path(__file__).name:
                    subprocess.run(("python3", str(test)), env=env, capture_output=True,
                                   cwd=test.parent)
            self.assertEqual(git(temp, "ls-files"), "")


if __name__ == "__main__":
    unittest.main()
