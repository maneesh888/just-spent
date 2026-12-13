#!/usr/bin/env bash
# Run iOS tests on a disposable Simulator that this script creates and deletes.
# It never reuses or erases a Simulator that already exists.
# It fails when xcodebuild fails, a test fails, or a requested target runs nothing.
# `all` is the CI mode: every target in one run, with coverage.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mode="${1:-}"
case "$mode" in
  unit) bundles=(JustSpentTests); options=(-only-testing:JustSpentTests -quiet) ;;
  ui) bundles=(JustSpentUITests); options=(-only-testing:JustSpentUITests -quiet) ;;
  all)
    bundles=(JustSpentTests JustSpentUITests)
    # Serial, so a small CI runner does not clone Simulators.
    options=(-enableCodeCoverage YES -parallel-testing-enabled NO)
    ;;
  *) echo "Usage: ios-test.sh unit|ui|all" >&2; exit 2 ;;
esac

result="${JUST_SPENT_RESULT_BUNDLE:-$ROOT/.ci-results/ios-$mode-$$.xcresult}"
[[ ! -e "$result" ]] || { echo "Result bundle already exists: $result" >&2; exit 1; }

device_type="${JUST_SPENT_SIM_DEVICE_TYPE:-com.apple.CoreSimulator.SimDeviceType.iPhone-17-Pro}"
sdk="$(xcrun --sdk iphonesimulator --show-sdk-version)"
# The runtime matching the Xcode SDK, else the newest; either must support the device type.
runtime="${JUST_SPENT_SIM_RUNTIME:-$(xcrun simctl list runtimes --json | python3 -I -c '
import json, sys
found = [r for r in json.load(sys.stdin)["runtimes"]
         if r.get("isAvailable") and r.get("platform") == "iOS"
         and any(d["identifier"] == sys.argv[1] for d in r.get("supportedDeviceTypes", []))]
found.sort(key=lambda r: [int(p) for p in r["version"].split(".")])
matching = [r for r in found if r["version"].split(".")[:2] == sys.argv[2].split(".")[:2]]
print((matching or found)[-1]["identifier"] if found else "")' "$device_type" "$sdk")}"
[[ -n "$runtime" ]] || { echo "No available iOS runtime supports $device_type." >&2; exit 1; }

udid="$(xcrun simctl create "justspent-gate-$$" "$device_type" "$runtime")"
trap 'xcrun simctl delete "$udid" >/dev/null 2>&1 || true' EXIT

echo "iOS Simulator SDK $sdk, runtime $runtime, device $device_type"

if [[ "$mode" == all ]]; then
  xcrun simctl boot "$udid"
  xcrun simctl bootstatus "$udid" -b
  xcrun simctl privacy "$udid" grant microphone com.justspent.app ||
    echo "warning: microphone permission was not granted" >&2
fi

status=0
xcodebuild test \
  -project "$ROOT/ios/JustSpent/JustSpent.xcodeproj" \
  -scheme JustSpent \
  -destination "platform=iOS Simulator,id=$udid" \
  -derivedDataPath "$ROOT/.ci-results/derived-ios" \
  -resultBundlePath "$result" \
  "${options[@]}" || status=$?

report=0
if [[ -d "$result" ]]; then
  xcrun xcresulttool get test-results tests --path "$result" |
    python3 -I "$ROOT/scripts/workflow/ios-test-summary.py" "${bundles[@]}" || report=1
else
  echo "No test result bundle was written, so no tests are proven to have run." >&2
  report=1
fi

[[ "$status" -eq 0 ]] || exit "$status"
exit "$report"
