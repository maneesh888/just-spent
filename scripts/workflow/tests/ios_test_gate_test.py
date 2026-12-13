#!/usr/bin/env python3
"""The iOS test gate fails when tests fail or never run, and CI cannot hide it."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts/workflow/ios-test.sh"
DEVICE = "com.apple.CoreSimulator.SimDeviceType.iPhone-17-Pro"
CLEAN_ENV = {k: v for k, v in os.environ.items()
             if not k.startswith(("GIT_", "JUST_SPENT_"))}

FAKE_XCRUN = """#!/bin/sh
echo "$*" >> "$FAKE_DIR/calls"
case "$*" in
  *"--show-sdk-version"*) echo "$FAKE_SDK" ;;
  "simctl list runtimes --json") cat "$FAKE_DIR/runtimes.json" ;;
  "simctl create "*) echo FAKE-UDID ;;
  "xcresulttool get test-results tests "*) cat "$FAKE_DIR/tests.json" ;;
esac
"""

FAKE_XCODEBUILD = """#!/bin/sh
echo "xcodebuild $*" >> "$FAKE_DIR/calls"
while [ $# -gt 0 ]; do
  [ "$1" = -resultBundlePath ] && [ -n "$FAKE_WRITES_BUNDLE" ] && mkdir -p "$2"
  shift
done
exit "$FAKE_STATUS"
"""


def runtime(version):
    return {"identifier": f"runtime-{version}", "version": version, "platform": "iOS",
            "isAvailable": True, "supportedDeviceTypes": [{"identifier": DEVICE}]}


def case(name, result):
    return {"nodeType": "Test Case", "name": name, "result": result}


def bundle(kind, name, *cases):
    suite = {"nodeType": "Test Suite", "name": "Suite", "children": list(cases)}
    return {"nodeType": kind, "name": name, "children": [suite]}


def results(unit=("Passed",), ui=("Passed",)):
    bundles = [
        bundle("Unit test bundle", "JustSpentTests",
               *(case(f"unit{i}()", r) for i, r in enumerate(unit))),
        bundle("UI test bundle", "JustSpentUITests",
               *(case(f"ui{i}()", r) for i, r in enumerate(ui))),
    ]
    return {"testNodes": [{"nodeType": "Test Plan", "name": "Plan", "children": bundles}]}


class IosTestScriptTests(unittest.TestCase):
    def run_gate(self, mode="all", status=0, tests=None, writes_bundle=True,
                 sdk="26.5", runtimes=("26.5",)):
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp)
            for name, body in (("xcrun", FAKE_XCRUN), ("xcodebuild", FAKE_XCODEBUILD)):
                (fake / name).write_text(body)
                (fake / name).chmod(0o755)
            (fake / "runtimes.json").write_text(
                json.dumps({"runtimes": [runtime(v) for v in runtimes]}))
            (fake / "tests.json").write_text(json.dumps(tests or results()))
            env = CLEAN_ENV | {
                "PATH": f"{temp}:{CLEAN_ENV['PATH']}",
                "FAKE_DIR": temp,
                "FAKE_SDK": sdk,
                "FAKE_STATUS": str(status),
                "FAKE_WRITES_BUNDLE": "1" if writes_bundle else "",
                "JUST_SPENT_RESULT_BUNDLE": str(fake / "out.xcresult"),
            }
            done = subprocess.run((str(SCRIPT), mode), env=env, capture_output=True, text=True)
            calls = (fake / "calls").read_text().splitlines()
            return done, done.stdout + done.stderr, calls

    def test_passing_run_reports_counts(self):
        done, output, _ = self.run_gate(
            tests=results(unit=("Passed", "Skipped", "Expected Failure"), ui=("Passed",)))
        self.assertEqual(done.returncode, 0, output)
        self.assertIn("JustSpentTests: executed 2, passed 1, failed 0, "
                      "expected failures 1, skipped 1", output)
        self.assertIn("Total: executed 3, passed 2, failed 0, "
                      "expected failures 1, skipped 1", output)

    def test_failing_xcodebuild_fails_the_gate_and_still_reports(self):
        done, output, _ = self.run_gate(status=65, tests=results(unit=("Failed",)))
        self.assertEqual(done.returncode, 65, output)
        self.assertIn("FAILED JustSpentTests/Suite/unit0()", output)

    def test_failing_xcodebuild_fails_even_when_the_results_look_clean(self):
        done, output, _ = self.run_gate(status=70, writes_bundle=False)
        self.assertEqual(done.returncode, 70, output)

    def test_failed_test_fails_even_when_xcodebuild_reports_success(self):
        done, output, _ = self.run_gate(tests=results(ui=("Failed",)))
        self.assertNotEqual(done.returncode, 0, output)

    def test_missing_result_bundle_fails(self):
        done, output, _ = self.run_gate(writes_bundle=False)
        self.assertNotEqual(done.returncode, 0, output)

    def test_a_bundle_that_executes_nothing_fails(self):
        for tests in (results(ui=()), results(ui=("Skipped",)), {"testNodes": []}):
            with self.subTest(tests=tests):
                done, output, _ = self.run_gate(tests=tests)
                self.assertNotEqual(done.returncode, 0, output)

    def test_unit_mode_does_not_require_ui_tests(self):
        done, output, calls = self.run_gate(mode="unit", tests=results(ui=()))
        self.assertEqual(done.returncode, 0, output)
        self.assertTrue(any("-only-testing:JustSpentTests" in c for c in calls), calls)

    def test_all_mode_runs_every_target_on_a_disposable_simulator(self):
        done, output, calls = self.run_gate()
        self.assertEqual(done.returncode, 0, output)
        build = next(c for c in calls if c.startswith("xcodebuild "))
        self.assertNotIn("-only-testing", build)
        self.assertIn("id=FAKE-UDID", build)
        self.assertIn("-enableCodeCoverage YES", build)
        self.assertIn("simctl delete FAKE-UDID", calls)

    def test_runtime_matches_the_selected_sdk_over_a_newer_one(self):
        done, output, calls = self.run_gate(sdk="26.2", runtimes=("18.6", "26.2", "26.5"))
        self.assertEqual(done.returncode, 0, output)
        create = next(c for c in calls if c.startswith("simctl create "))
        self.assertTrue(create.endswith("runtime-26.2"), create)

    def test_newest_runtime_is_used_when_none_matches_the_sdk(self):
        done, output, calls = self.run_gate(sdk="99.0", runtimes=("18.6", "26.5"))
        self.assertEqual(done.returncode, 0, output)
        create = next(c for c in calls if c.startswith("simctl create "))
        self.assertTrue(create.endswith("runtime-26.5"), create)


class IosWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / ".github/workflows/ci-ios.yml").read_text()

    def test_tests_run_through_the_gate_script(self):
        lines = [line.strip() for line in self.text.splitlines()
                 if "ios-test.sh" in line and not line.strip().startswith("#")]
        self.assertEqual(lines, ["run: ./scripts/workflow/ios-test.sh all"])

    def test_nothing_can_swallow_a_test_failure(self):
        for hole in ("continue-on-error", "xcpretty", "xcodebuild test",
                     "xcodebuild clean"):
            self.assertNotIn(hole, self.text)

    def test_required_check_name_is_unchanged(self):
        self.assertIn("name: iOS Build & Test", self.text)


if __name__ == "__main__":
    unittest.main()
