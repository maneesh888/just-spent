#!/usr/bin/env bash
# Run iOS tests on a disposable Simulator that this script creates and deletes.
# It never reuses or erases a Simulator that already exists.
# Tests run serially: parallel testing clones the Simulator and can fill the disk.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
case "${1:-}" in
  unit) target=JustSpentTests ;;
  ui) target=JustSpentUITests ;;
  *) echo "Usage: ios-test.sh unit|ui" >&2; exit 2 ;;
esac

device_type="${JUST_SPENT_SIM_DEVICE_TYPE:-com.apple.CoreSimulator.SimDeviceType.iPhone-17-Pro}"
# Newest runtime that supports the device type; the newest runtime may not.
runtime="${JUST_SPENT_SIM_RUNTIME:-$(xcrun simctl list runtimes --json | python3 -I -c '
import json, sys
found = [r for r in json.load(sys.stdin)["runtimes"]
         if r.get("isAvailable") and r.get("platform") == "iOS"
         and any(d["identifier"] == sys.argv[1] for d in r.get("supportedDeviceTypes", []))]
found.sort(key=lambda r: [int(p) for p in r["version"].split(".")])
print(found[-1]["identifier"] if found else "")' "$device_type")}"
[[ -n "$runtime" ]] || { echo "No available iOS runtime supports $device_type." >&2; exit 1; }

udid="$(xcrun simctl create "justspent-gate-$$" "$device_type" "$runtime")"
trap 'xcrun simctl delete "$udid" >/dev/null 2>&1 || true' EXIT

xcodebuild test \
  -project "$ROOT/ios/JustSpent/JustSpent.xcodeproj" \
  -scheme JustSpent \
  -destination "platform=iOS Simulator,id=$udid" \
  -only-testing:"$target" \
  -parallel-testing-enabled NO \
  -derivedDataPath "${JUST_SPENT_DERIVED_DATA:-$ROOT/.ci-results/derived-ios}" \
  -quiet
