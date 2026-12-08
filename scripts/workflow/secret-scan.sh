#!/usr/bin/env bash
# Fail on tracked signing/private files and on secret-looking content.
# Findings name the file only; matching content is never printed.
set -euo pipefail

ROOT="${JUST_SPENT_REPOSITORY_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
DEBT="${JUST_SPENT_KNOWN_DEBT:-$ROOT/scripts/workflow/known-debt.txt}"
failed=0

recorded() {
  [[ -f "$DEBT" ]] && grep -Fxq -- "$1" "$DEBT"
}

while IFS= read -r -d '' path; do
  case "$path" in
    *.example) continue ;;
  esac
  if recorded "tracked-private $path"; then
    echo "WARNING: known exposure still tracked: $path (rotate the credential, then untrack it)." >&2
  else
    echo "Private or signing file is tracked: $path" >&2
    failed=1
  fi
done < <(
  git -C "$ROOT" ls-files -z -- \
    ':(glob)**/*.keystore' ':(glob)**/*.jks' ':(glob)**/*keystore.properties' \
    ':(glob)**/*.p12' ':(glob)**/*.p8' ':(glob)**/*.mobileprovision' \
    ':(glob)**/.env' ':(glob)**/.env.*' \
    ':(glob)**/*service-account*.json' ':(glob)**/*play-store-key*.json'
)

status=0
matches="$(git -C "$ROOT" grep --untracked -I -l -E \
  -e 'sk-[A-Za-z0-9_-]{20,}' \
  -e 'gh[pousr]_[A-Za-z0-9]{30,}' \
  -e 'AIza[0-9A-Za-z_-]{35}' \
  -e '-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----' \
  -- .)" || status=$?
case "$status" in
  0)
    while IFS= read -r path; do
      if recorded "secret-pattern $path"; then
        echo "WARNING: recorded secret-pattern match: $path" >&2
      else
        echo "Potential secret material in: $path" >&2
        failed=1
      fi
    done <<< "$matches"
    ;;
  1) ;;
  *) echo "Secret scan could not complete (git grep exit $status)." >&2; exit "$status" ;;
esac

[[ "$failed" -eq 0 ]] || exit 1
echo "Secret scan passed."
