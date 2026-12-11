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
    *.example) continue ;;  # content is still scanned below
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
    ':(glob)**/*.pem' ':(glob)**/*.key' \
    ':(glob)**/.env' ':(glob)**/.env.*' \
    ':(glob)**/*service-account*.json' ':(glob)**/*play-store-key*.json'
)

report() {
  local path
  while IFS= read -r path; do
    [[ -n "$path" ]] || continue
    if recorded "secret-pattern $path"; then
      echo "WARNING: recorded secret-pattern match: $path" >&2
    else
      echo "Potential secret material in: $path" >&2
      failed=1
    fi
  done <<< "$1"
}

search() {
  local status=0
  git -C "$ROOT" grep --untracked -I -E "$@" || status=$?
  [[ "$status" -le 1 ]] || { echo "Secret scan could not complete (git grep exit $status)." >&2; exit "$status"; }
}

matches="$(search -l \
  -e '(^|[^A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}' \
  -e 'gh[pousr]_[A-Za-z0-9]{30,}' \
  -e 'github_pat_[A-Za-z0-9_]{22,}' \
  -e 'xox[baprs]-[A-Za-z0-9-]{10,}' \
  -e '(^|[^A-Z0-9])AKIA[0-9A-Z]{16}([^A-Z0-9]|$)' \
  -e 'AIza[0-9A-Za-z_-]{35}' \
  -e '-----BEGIN [A-Z ]*PRIVATE KEY( BLOCK)?-----' \
  -- .)"
report "$matches"

# Literal signing passwords in properties, shell, YAML, JSON and Gradle forms, matched anywhere in
# a line. Placeholders, variables, code that reads a secret and the public debug default pass.
name='(store|key)[ _.-]?password'
assignments="$(search -i -n \
  -e "$name[\"']?([[:space:]]*[=:]|[[:space:]]+[\"'])[[:space:]]*[^[:space:]]" \
  -e "$name.*(\?:|[|][|]|[?][?])[[:space:]]*[\"']" \
  -- .)"
literals="$(awk -v name="$name" '{
  path = $0; sub(/:.*/, "", path)
  rest = tolower($0); sub(/^[^:]*:[0-9]+:/, "", rest)
  if (!match(rest, name)) next
  rest = substr(rest, RSTART + RLENGTH)
  sub(/^["\047]/, "", rest)
  if (!sub(/^[[:space:]]*[=:][[:space:]]*/, "", rest)) sub(/^[[:space:]]+/, "", rest)
  quote = substr(rest, 1, 1); quoted = (quote == "\"" || quote == "\047")
  value = quoted ? substr(rest, 2) : rest
  if (value ~ /(\?:|[|][|]|[?][?])[[:space:]]*["\047][^"\047${<]/ && value !~ /(\?:|[|][|]|[?][?])[[:space:]]*["\047]["\047]/) { print path; next }
  if (value ~ /^(your[ _.-]|example|xxx|[<]|[$]|[{]|[*][*]|[.][.][.])/) next
  if (value ~ /^android["\047]?[[:space:]]*[;,})]?[[:space:]]*$/) next
  if (quoted && substr(rest, 2, 1) == quote) next
  if (!quoted && value ~ /[(\[]/) next
  if (!quoted && path ~ /\.(kt|kts|gradle|java|groovy|swift|py|rb|md)$/) next
  if (!quoted && value ~ /^(string|string[?]|var|val)([^a-z0-9]|$)/) next
  print path
}' <<< "$assignments" | sort -u)"
report "$literals"

[[ "$failed" -eq 0 ]] || exit 1
echo "Secret scan passed."
