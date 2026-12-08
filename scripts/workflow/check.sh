#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DEBT="$ROOT/scripts/workflow/known-debt.txt"
export PYTHONDONTWRITEBYTECODE=1

usage() {
  cat <<'USAGE'
Usage: ./scripts/workflow/check.sh [--hygiene|--quick|--full] [--platform android|ios|full]

  --hygiene  Syntax, secrets, workflow policy, architecture ratchet, whitespace.
  --quick    Hygiene plus unit tests for the selected platform. Default.
  --full     Quick plus UI tests (Android needs a running emulator).
USAGE
}

mode=--quick
platform=full
while [[ $# -gt 0 ]]; do
  case "$1" in
    --hygiene|--quick|--full) mode="$1" ;;
    --platform) platform="${2:-}"; shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done
case "$platform" in
  android|ios|full) ;;
  *) echo "Unknown platform: $platform" >&2; exit 2 ;;
esac

listed() {
  git -C "$ROOT" ls-files --cached --others --exclude-standard -z -- "$@"
}

run_hygiene() {
  local file test
  while IFS= read -r -d '' file; do
    [[ -f "$ROOT/$file" ]] || continue
    bash -n "$ROOT/$file"
  done < <(listed '*.sh' '.githooks/*' 'just-spent')
  while IFS= read -r -d '' file; do
    [[ -f "$ROOT/$file" ]] || continue
    ruby -ryaml -e 'YAML.parse_file(ARGV.fetch(0))' "$ROOT/$file"
  done < <(listed '*.yml' '*.yaml')
  while IFS= read -r -d '' file; do
    [[ -f "$ROOT/$file" ]] || continue
    grep -Fxq -- "invalid-json $file" "$DEBT" && continue
    python3 -I -c 'import json,sys; json.load(open(sys.argv[1], encoding="utf-8"))' "$ROOT/$file" ||
      { echo "Invalid JSON: $file" >&2; exit 1; }
  done < <(listed '*.json' ':!.ua/**' ':!android/gradle-8.2/**')

  "$ROOT/scripts/workflow/secret-scan.sh"
  for test in "$ROOT"/scripts/workflow/tests/*.py; do python3 "$test"; done
  for test in "$ROOT"/scripts/workflow/tests/*.sh; do "$test"; done
  (cd "$ROOT/scripts/architecture" && python3 -m unittest -q test_depgraph)
  python3 "$ROOT/scripts/architecture/depgraph.py" check
  git -C "$ROOT" diff --check
  git -C "$ROOT" diff --cached --check
  echo "Hygiene checks passed."
}

android_unit() {
  (cd "$ROOT/android" && ./gradlew testDebugUnitTest)
}

android_ui() {
  local serial
  serial="$(adb devices | awk '$1 ~ /^emulator-[0-9]+$/ && $2 == "device" { print $1; exit }')"
  [[ -n "$serial" ]] || { echo "Android UI tests need a running emulator." >&2; exit 1; }
  # ANDROID_SERIAL keeps Gradle from installing onto any attached physical device.
  (cd "$ROOT/android" && ANDROID_SERIAL="$serial" ./gradlew connectedDebugAndroidTest)
}

run_unit() {
  [[ "$platform" == ios ]] || android_unit
  [[ "$platform" == android ]] || "$ROOT/scripts/workflow/ios-test.sh" unit
}

run_ui() {
  [[ "$platform" == ios ]] || android_ui
  [[ "$platform" == android ]] || "$ROOT/scripts/workflow/ios-test.sh" ui
}

run_hygiene
[[ "$mode" == --hygiene ]] && exit 0
run_unit
[[ "$mode" == --full ]] && run_ui
echo "${mode#--} checks passed for platform: $platform."
