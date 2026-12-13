#!/usr/bin/env python3
"""Policy tests for diff-proportional verification scope."""

import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent.parent / "verification-scope.py"
SPEC = importlib.util.spec_from_file_location("verification_scope", SCRIPT)
scope = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scope)

OLD, NEW, ZERO = "a" * 40, "b" * 40, "0" * 40

# Git hooks export GIT_DIR and GIT_INDEX_FILE; temporary repositories must not inherit them.
CLEAN_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def raw(*changes):
    out = b""
    for path, status, before, after in changes:
        out += f":{before} {after} {OLD} {NEW} {status}\0{path}\0".encode()
    return out


def modified(*paths):
    return raw(*((p, "M", "100644", "100644") for p in paths))


class ClassifyTests(unittest.TestCase):
    def test_ordinary_documentation(self):
        self.assertEqual(scope.classify(modified("docs/ui-design-spec.md", "KNOWN_ISSUES.md")), "docs")

    def test_policy_documents_need_full(self):
        for path in ("AGENTS.md", "CLAUDE.md", "README.md", "docs/workflow/x.md",
                     "docs/TESTING-GUIDE.md", ".claude/agents/pr-reviewer.md"):
            self.assertEqual(scope.classify(modified(path)), "full", path)

    def test_single_platform(self):
        self.assertEqual(scope.classify(modified("android/app/src/main/A.kt", "docs/a.md")), "android")
        self.assertEqual(scope.classify(modified("ios/JustSpent/A.swift")), "ios")

    def test_cross_platform_shared_and_unknown_need_full(self):
        self.assertEqual(scope.classify(modified("android/a.kt", "ios/a.swift")), "full")
        for path in ("shared/currencies.json", "scripts/workflow/check.sh", "new-thing"):
            self.assertEqual(scope.classify(modified(path)), "full", path)

    def test_malformed_empty_and_unusual_modes_need_full(self):
        self.assertEqual(scope.classify(b""), "full")
        self.assertEqual(scope.classify(b"garbage\0"), "full")
        self.assertEqual(scope.classify(raw(("docs/a.md", "A", "000000", "120000"))), "full")
        self.assertEqual(scope.classify(raw(("docs/a.md", "T", "100644", "120000"))), "full")


class StagedTests(unittest.TestCase):
    def test_reads_the_staged_diff(self):
        with tempfile.TemporaryDirectory() as repo:
            def git(*args):
                subprocess.run(("git", "-C", repo, *args), check=True, capture_output=True,
                               env=CLEAN_ENV)
            git("init", "-q")
            git("-c", "user.name=t", "-c", "user.email=t@example.invalid",
                "commit", "-q", "--allow-empty", "-m", "base")
            (Path(repo) / "ios").mkdir()
            (Path(repo) / "ios" / "a.swift").write_text("//\n")
            git("add", ".")
            out = subprocess.check_output(("python3", "-I", str(SCRIPT), "--staged"), cwd=repo)
            self.assertEqual(out.strip(), b"ios")


if __name__ == "__main__":
    unittest.main()
