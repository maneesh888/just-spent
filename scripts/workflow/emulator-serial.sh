#!/usr/bin/env bash
# Print the running emulator's serial. Never lists devices, so no phone is enumerated.
set -euo pipefail

serial="$(adb -e get-serialno 2>/dev/null || true)"
[[ "$serial" == emulator-* ]] || { echo "Android UI tests need exactly one running emulator." >&2; exit 1; }
echo "$serial"
