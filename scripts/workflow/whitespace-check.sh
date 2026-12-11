#!/usr/bin/env bash
# Whitespace errors in the working tree, the index and the commits since the base.
set -euo pipefail

ROOT="${JUST_SPENT_REPOSITORY_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
base_ref="${JUST_SPENT_BASE_REF:-origin/develop}"

git -C "$ROOT" diff --check
git -C "$ROOT" diff --cached --check
if git -C "$ROOT" rev-parse --verify --quiet "$base_ref^{commit}" >/dev/null; then
  git -C "$ROOT" diff --check "$base_ref...HEAD"
else
  echo "WARNING: cannot resolve $base_ref; committed whitespace was not checked." >&2
fi
