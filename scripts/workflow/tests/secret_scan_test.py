#!/usr/bin/env python3
"""Policy tests for the repository secret scan."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent.parent / "secret-scan.sh"


class SecretScanTests(unittest.TestCase):
    def scan(self, files, debt=""):
        with tempfile.TemporaryDirectory() as repo:
            subprocess.run(("git", "-C", repo, "init", "-q"), check=True)
            for name, content in files.items():
                path = Path(repo) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
            subprocess.run(("git", "-C", repo, "add", "-f", "."), check=True)
            debt_file = Path(repo) / ".git" / "debt.txt"
            debt_file.write_text(debt)
            env = os.environ | {"JUST_SPENT_REPOSITORY_ROOT": repo,
                                "JUST_SPENT_KNOWN_DEBT": str(debt_file)}
            return subprocess.run((str(SCRIPT),), env=env, capture_output=True, text=True)

    def test_clean_repository_passes(self):
        result = self.scan({"a.kt": "class A\n", "keystore.properties.example": "X=y\n"})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_tracked_signing_files_fail(self):
        for name in ("release.keystore", "android/keystore.properties", ".env", "k.p12"):
            self.assertEqual(self.scan({name: "x\n"}).returncode, 1, name)

    def test_recorded_exposure_warns_loudly_but_passes(self):
        result = self.scan({"keystore.properties": "x\n"},
                           "tracked-private keystore.properties\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("WARNING", result.stderr)

    def test_secret_content_fails_without_echoing_it(self):
        fake = "sk-" + "A1b2" * 8
        result = self.scan({"a.kt": f'val k = "{fake}"\n'})
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(fake, result.stdout + result.stderr)

    def test_private_key_block_fails(self):
        header = "-----BEGIN " + "RSA PRIVATE KEY-----"
        self.assertEqual(self.scan({"k.txt": header + "\n"}).returncode, 1)


if __name__ == "__main__":
    unittest.main()
