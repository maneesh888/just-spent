#!/usr/bin/env python3
"""Policy tests for the repository secret scan."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent.parent / "secret-scan.sh"
# Git hooks export GIT_DIR and GIT_INDEX_FILE; temporary repositories must not inherit them.
CLEAN_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


class SecretScanTests(unittest.TestCase):
    def scan(self, files, debt=""):
        with tempfile.TemporaryDirectory() as repo:
            subprocess.run(("git", "-C", repo, "init", "-q"), check=True, env=CLEAN_ENV)
            for name, content in files.items():
                path = Path(repo) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
            subprocess.run(("git", "-C", repo, "add", "-f", "."), check=True, env=CLEAN_ENV)
            debt_file = Path(repo) / ".git" / "debt.txt"
            debt_file.write_text(debt)
            env = CLEAN_ENV | {"JUST_SPENT_REPOSITORY_ROOT": repo,
                                "JUST_SPENT_KNOWN_DEBT": str(debt_file)}
            return subprocess.run((str(SCRIPT),), env=env, capture_output=True, text=True)

    def test_clean_repository_passes(self):
        result = self.scan({"a.kt": "class A\n", "keystore.properties.example": "X=y\n"})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_tracked_signing_files_fail(self):
        for name in ("release.keystore", "android/keystore.properties", ".env", "k.p12",
                     "k.pem", "certs/upload.key"):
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

    def test_other_credential_shapes_fail(self):
        begin = "-----BEGIN "
        for fake in ("AKIA" + "ABCD1234" * 2,
                     "github_" + "pat_" + "a1B2" * 12,
                     begin + "ENCRYPTED PRIVATE KEY-----",
                     begin + "DSA PRIVATE KEY-----",
                     begin + "PGP PRIVATE KEY BLOCK-----"):
            self.assertEqual(self.scan({"a.txt": fake + "\n"}).returncode, 1, fake[:12])

    def test_literal_signing_password_fails_even_in_examples(self):
        value = "Zq9!" + "tr0ub4dor"
        for name in ("signing.properties", "android/keystore.properties.example", "env.sh"):
            for key in ("RELEASE_STORE_PASSWORD", "RELEASE_KEY_PASSWORD", "keyPassword"):
                prefix = "export " if name == "env.sh" else ""
                result = self.scan({name: f"{prefix}{key}={value}\n"})
                self.assertEqual(result.returncode, 1, (name, key))
                self.assertNotIn(value, result.stdout + result.stderr)

    def test_literal_signing_passwords_in_every_common_form_fail(self):
        value = "Zq9!" + "tr0ub4dor"
        forms = {
            "android/app/build.gradle.kts": f'storePassword = "{value}"\n',
            "android/app/build.gradle": f"storePassword '{value}'\n",
            "signing.properties": f"RELEASE_STORE_PASSWORD = {value}\n",
            "ci.yml": f"      RELEASE_KEY_PASSWORD: {value}\n",
            "ci2.yml": f'      RELEASE_KEY_PASSWORD: "{value}"\n',
        }
        for name, line in forms.items():
            result = self.scan({name: line})
            self.assertEqual(result.returncode, 1, name)
            self.assertNotIn(value, result.stdout + result.stderr)

    def test_more_signing_password_forms_fail(self):
        value = "Zq9!" + "tr0ub4dor"
        forms = {
            "a/build.gradle.kts": f'val storePassword = "{value}"\n',
            "b/build.gradle.kts": f'signingConfig.storePassword = "{value}"\n',
            "c/build.gradle": f'release {{ storePassword "{value}" }}\n',
            "d.json": f'{{"storePassword": "{value}"}}\n',
            "e.yml": f"env: {{ KEYSTORE_PASSWORD: {value} }}\n",
            "f.yml": f"  - KEYSTORE_PASSWORD={value}\n",
            "g.properties": f"android.injected.signing.store.password={value}\n",
            "h.properties": "store" + "Password=" + "change" + "me123\n",
            "i.txt": "xox" + "b-" + "1234567890-abcdefghij\n",
        }
        for name, line in forms.items():
            result = self.scan({name: line})
            self.assertEqual(result.returncode, 1, name)
            self.assertNotIn(value, result.stdout + result.stderr)

    def test_literal_fallbacks_and_look_alike_placeholders_fail(self):
        value = "Zq9!" + "tr0ub4dor"
        forms = {
            "a.kts": f'storePassword = System.getenv("STORE_PASSWORD") ?: "{value}"\n',
            "b.gradle": f"keyPassword project.findProperty('kp') ?: '{value}'\n",
            "c.gradle": f'storePassword = props["p"] || "{value}"\n',
            "d.properties": "store" + "Password=" + "your" + "Hunter2\n",
        }
        for name, line in forms.items():
            result = self.scan({name: line})
            self.assertEqual(result.returncode, 1, name)
            self.assertNotIn(value, result.stdout + result.stderr)

    def test_prose_and_declarations_about_passwords_pass(self):
        files = {"docs/guide.md": "Keystore password: the password you chose when creating it\n",
                 "a.kt": "val storePassword: String = props.getProperty(\"store\")\n",
                 "b.kts": "var keyPassword: String? = null\n",
                 "c.md": "Set `storePassword` in keystore.properties (never commit it)\n"}
        result = self.scan(files)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_signing_code_that_reads_a_secret_passes(self):
        lines = ('storePassword = keystoreProperties["RELEASE_STORE_PASSWORD"] as String\n'
                 'keyPassword = System.getenv("RELEASE_KEY_PASSWORD")\n'
                 'storePassword = props.getProperty("store")\n'
                 'RELEASE_STORE_PASSWORD = your_password_here\n'
                 'RELEASE_KEY_PASSWORD: ${{ secrets.ANDROID_KEY_PASSWORD }}\n')
        result = self.scan({"android/app/build.gradle.kts": lines})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_placeholder_passwords_pass(self):
        values = ("your_keystore_password", "<password>", "$STORE_PASSWORD", "android",
                  "${{ secrets.ANDROID_KEYSTORE_PASSWORD }}", '"$STORE_PASSWORD"', "")
        body = "".join(f"RELEASE_STORE_PASSWORD={v}\n" for v in values)
        result = self.scan({"deploy.yml.txt": body})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_hyphenated_words_are_not_keys(self):
        result = self.scan({"a.md": "See docs/task-based-agent-and-model-routing.md\n"})
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
