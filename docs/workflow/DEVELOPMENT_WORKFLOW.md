# Development Workflow Mechanics

Load when a step in `AGENTS.md` needs detail.

## Gate

`scripts/workflow/check.sh`:

| Mode | Runs |
|---|---|
| `--hygiene` | `bash -n`, YAML and JSON parse, `scripts/workflow/secret-scan.sh`, workflow policy tests, architecture tests and ratchet, whitespace |
| `--quick` | Hygiene plus `testDebugUnitTest` and/or iOS `JustSpentTests` |
| `--full` | Quick plus `connectedDebugAndroidTest` on an emulator and/or `JustSpentUITests` |

`--platform android|ios|full` narrows it. The first Android run may download the Gradle version the
wrapper names.

`scripts/workflow/verification-scope.py` returns `docs`, `android`, `ios` or `full`. Policy
documents, `shared/`, scripts, CI, mixed platforms and anything unrecognized are `full`. Hooks run
the classifier from the trusted base revision, so a change cannot weaken its own gate; before the
classifier is committed they fall back to `full`.

## Hooks

`./scripts/workflow/install-hooks.sh` points `core.hooksPath` at `.githooks/`. It replaces the
older `.git/hooks/pre-commit` and `post-commit`. The old interactive "missing test file" prompt is
not carried over; test-first is enforced by `AGENTS.md` and review. The older
`scripts/install-hooks.sh` and `scripts/pre-commit.template` are superseded; do not run them (plan
P1.4 removes them).

- `pre-commit`: blocks `main` and `develop`, refuses unstaged or untracked files (except
  `.claude/settings.local.json`), runs the classified gate with unit tests.
- `pre-push`: requires a clean tree and HEAD-matching refs, classifies against `origin/develop`,
  runs the classified gate with unit tests. UI suites run at PR readiness with `--full`.

## Simulators and emulators

`scripts/workflow/ios-test.sh` creates a uniquely named Simulator, tests on it and deletes only
that one. `JUST_SPENT_SIM_RUNTIME` and `JUST_SPENT_SIM_DEVICE_TYPE` override the choice. Android UI
tests pin `ANDROID_SERIAL` to an emulator so no phone is touched.

## Runtime smoke checklist

On each affected platform: fresh launch; onboarding currency; add an expense by voice or its
fallback; confirm it appears under the right currency tab; edit; delete with confirmation; relaunch
and confirm persistence; for assistant work, enter through the deep link or intent:

```bash
adb -e shell am start -a android.intent.action.VIEW -d "justspent://expense"
```

Check `android/app/src/main/AndroidManifest.xml` and `res/xml/shortcuts.xml` for the exact link
parameters before relying on a URL.

## Architecture ratchet

`scripts/architecture/boundaries.json` defines layers, forbidden dependencies and the line budget.
`baseline.json` records today's debt. `check` fails on anything new or grown; run `baseline` only
after an improvement.
