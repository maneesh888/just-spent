#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
current="$(git -C "$ROOT" config --local --get core.hooksPath || true)"
if [[ -n "$current" && "$current" != .githooks ]]; then
  echo "A different core.hooksPath is configured: $current" >&2
  exit 1
fi
git -C "$ROOT" config --local core.hooksPath .githooks
echo "Enabled .githooks/. Hooks previously in .git/hooks/ no longer run."
echo "To revert: git config --local --unset core.hooksPath"
