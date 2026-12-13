#!/usr/bin/env python3
"""The iOS gate stays small on disk and deletes only the Simulator it created."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts/workflow/ios-test.sh"
CLEAN_ENV = {k: v for k, v in os.environ.items()
             if not k.startswith(("GIT_", "JUST_SPENT_"))}

FAKE_XCRUN = """#!/bin/sh
echo "$*" >> "$FAKE_DIR/xcrun.log"
case "$*" in
  "simctl create "*) echo FAKE-UDID ;;
esac
"""

# One argument per line, so a path with spaces stays one argument.
FAKE_XCODEBUILD = """#!/bin/sh
printf '%s\\n' "$@" > "$FAKE_DIR/xcodebuild.log"
exit "$FAKE_STATUS"
"""


class IosTestDiskTests(unittest.TestCase):
    def run_gate(self, mode, status=0, **overrides):
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp)
            for name, body in (("xcrun", FAKE_XCRUN), ("xcodebuild", FAKE_XCODEBUILD)):
                (fake / name).write_text(body)
                (fake / name).chmod(0o755)
            env = CLEAN_ENV | {
                "PATH": f"{temp}:{CLEAN_ENV['PATH']}",
                "FAKE_DIR": temp,
                "FAKE_STATUS": str(status),
                "JUST_SPENT_SIM_RUNTIME": "fake-runtime",
            } | overrides
            done = subprocess.run((str(SCRIPT), mode), env=env, capture_output=True, text=True)
            build = (fake / "xcodebuild.log").read_text().splitlines()
            xcrun = (fake / "xcrun.log").read_text().splitlines()
            return done, build, xcrun

    def value_of(self, build, option):
        self.assertIn(option, build)
        return build[build.index(option) + 1]

    def test_never_clones_the_simulator_for_parallel_testing(self):
        for mode in ("unit", "ui"):
            with self.subTest(mode=mode):
                _, build, _ = self.run_gate(mode)
                self.assertEqual(self.value_of(build, "-parallel-testing-enabled"), "NO")

    def test_derived_data_stays_in_the_checkout_by_default(self):
        _, build, _ = self.run_gate("unit")
        self.assertEqual(self.value_of(build, "-derivedDataPath"),
                         str(ROOT / ".ci-results/derived-ios"))

    def test_derived_data_can_be_moved(self):
        _, build, _ = self.run_gate("unit", JUST_SPENT_DERIVED_DATA="/tmp/other volume/derived")
        self.assertEqual(self.value_of(build, "-derivedDataPath"), "/tmp/other volume/derived")

    def test_deletes_only_the_simulator_it_created(self):
        for status in (0, 65):
            with self.subTest(status=status):
                done, build, xcrun = self.run_gate("ui", status=status)
                self.assertIn("platform=iOS Simulator,id=FAKE-UDID", build)
                destructive = [c for c in xcrun
                               if c.startswith(("simctl delete", "simctl erase", "simctl shutdown"))]
                self.assertEqual(destructive, ["simctl delete FAKE-UDID"])
                if status:
                    self.assertEqual(done.returncode, status)


if __name__ == "__main__":
    unittest.main()
