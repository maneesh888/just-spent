#!/usr/bin/env python3
"""Committed-whitespace check and emulator selection used by check.sh."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

WORKFLOW = Path(__file__).resolve().parents[1]
CLEAN_ENV = {k: v for k, v in os.environ.items()
             if not k.startswith(("GIT_", "JUST_SPENT_"))}


def git(repo, *args):
    subprocess.run(("git", "-C", repo, *args), env=CLEAN_ENV, check=True, capture_output=True)


class WhitespaceTests(unittest.TestCase):
    def check(self, content):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q", "-b", "develop")
            git(repo, "config", "user.email", "test@example.invalid")
            git(repo, "config", "user.name", "Test")
            git(repo, "commit", "-q", "--allow-empty", "-m", "base")
            git(repo, "checkout", "-q", "-b", "feature/x")
            (Path(repo) / "a.txt").write_text(content)
            git(repo, "add", "a.txt")
            git(repo, "commit", "-qm", "change")
            env = CLEAN_ENV | {"JUST_SPENT_REPOSITORY_ROOT": repo, "JUST_SPENT_BASE_REF": "develop"}
            return subprocess.run((str(WORKFLOW / "whitespace-check.sh"),), env=env,
                                  capture_output=True).returncode

    def test_committed_whitespace_errors_fail(self):
        self.assertNotEqual(self.check("trailing \n"), 0)

    def test_clean_commit_passes(self):
        self.assertEqual(self.check("clean\n"), 0)


class EmulatorSerialTests(unittest.TestCase):
    def run_with_adb(self, serial):
        with tempfile.TemporaryDirectory() as temp:
            log = Path(temp) / "log"
            adb = Path(temp) / "adb"
            adb.write_text(f'#!/bin/sh\necho "$*" >> "{log}"\necho "{serial}"\n')
            adb.chmod(0o755)
            env = CLEAN_ENV | {"PATH": f"{temp}:{CLEAN_ENV['PATH']}"}
            result = subprocess.run((str(WORKFLOW / "emulator-serial.sh"),), env=env,
                                    capture_output=True, text=True)
            return result, log.read_text().splitlines()

    def test_asks_only_the_emulator_and_never_lists_devices(self):
        result, calls = self.run_with_adb("emulator-5554")
        self.assertEqual((result.returncode, result.stdout.strip()), (0, "emulator-5554"))
        self.assertEqual(calls, ["-e get-serialno"])

    def test_anything_else_fails(self):
        result, _ = self.run_with_adb("unknown")
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
