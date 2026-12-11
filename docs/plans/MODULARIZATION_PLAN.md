# Cleanup and Modularization Plan

Evidence date: 2026-12-08, `develop` at `204b4ed`. A plan authorizes nothing; each item is executed
through `develop-just-spent`. Status lives in [WORK_QUEUE.md](WORK_QUEUE.md).

## How the evidence was produced

- Understand Anything 2.9.4 deterministic engine (scan, import map, tree-sitter symbols) over 335
  files, assembled into `.ua/knowledge-graph.json` (ignored by Git; open with
  `/understand-dashboard`). Its LLM summary agents were not run, so node summaries are mechanical.
- `scripts/architecture/depgraph.py`, written for this plan, because Swift and same-package Kotlin
  dependencies do not appear as imports. It links files by declared names.
- Direct checks of Xcode target membership, the Android manifest, Room setup, Git tracking and the
  GitHub rulesets.

Limit: name-based edges cannot see reflection, string interpolation or build-time generation.
Confirm every deletion with a build and tests.

## Diagnosis

The problem is not tangled code: **there are no dependency cycles** in either platform. It is
unsafe defaults, a lot of dead and uncompiled material, and a few oversized files that do
everything. That makes modularization very achievable.

### Urgent risks

| # | Finding | Evidence | Consequence |
|---|---|---|---|
| U1 | Android signing needs an owner follow-up | PR #76 stopped tracking signing files on `develop`; the rest is P0.1 | Release signing |
| U2 | Android drops all expenses on any schema change | `fallbackToDestructiveMigration()` in `DatabaseModule.kt` and `JustSpentDatabase.kt`; `exportSchema = false` | Silent user data loss on upgrade |
| U3 | Merge protection has gaps | `develop` requires no review and not the Android unit job; `main` has no ruleset and still carries `auto-merge.yml` | Untested or unreviewed changes can merge |
| U4 | 298 iOS test functions never run | `ios/JustSpentTests/` and `ios/JustSpentUITests/` belong to no Xcode target; 18 files, 4,899 lines. Compiled targets hold 181 unit and 120 UI test functions | Coverage claims are overstated |
| U5 | The iOS Siri intent handler is not built | `ios/JustSpent/SiriKit/IntentHandler.swift` (399 lines) has no extension target | Documented SiriKit intent support does not ship from this file |
| U7 | The required iOS CI check passes without running any iOS test | On 2026-12-11 the job log shows `Unable to find a destination` (no iPhone 16 Simulator on the runner) and `** TEST FAILED **`, yet the job succeeded: `ci-ios.yml` pipes `xcodebuild` into `xcpretty` without `pipefail` | A required check proves nothing about iOS; this also explains the 0.0% iOS coverage |
| U6 | The CI coverage report is not credible | The report on PR #76 read iOS 0.0% and Android 1.7% | The 80% coverage rule cannot be checked from CI |

### Structural debt

- **Layer violations (11, baselined):** the `Expense` entity depends on three Room converters (3);
  five iOS view files fetch, delete or save through Core Data themselves (8 entries: `ContentView`,
  `CurrencyExpenseListView`, `EditExpenseSheet`, `MultiCurrencyTabbedView`, `SingleCurrencyView`).
- **Oversize files (11 over 300 lines):** `ExpenseListWithVoiceScreen.kt` 697,
  `CurrencyExpenseListScreen.kt` 520, `VoiceRecordingManager.kt` 487,
  `VoiceDeepLinkActivity.kt` 475, `NumberPhraseParser.kt` 414, `JSONLoader.swift` 409,
  `ContentView.swift` 396, `VoiceExpenseViewModel.kt` 381, `SettingsScreen.kt` 371,
  `VoiceCommandProcessor.kt` 363, `MultiCurrencyTabbedScreen.kt` 357.
- **God view:** `ContentView.swift` references 16 other files and fetches Core Data itself.
- **Duplication:** `VoiceConfirmationDialog`, `ErrorContent`, `ProcessingContent` and
  `SuccessContent` each exist twice in Android UI; header and FAB are re-implemented per screen.
- **Money parsed as binary floating point:** amounts pass through `Double` in the voice parsers of
  both platforms (`VoiceCurrencyDetector.kt`, `NumberPhraseParser`, `VoiceCommandParser.swift` and
  their callers) although both databases store decimals.
- **Possible sensitive logging:** 12 Android and 7 iOS log statements mention a transcript,
  command, merchant or amount. Audit them.
- **Latent second database:** `JustSpentDatabase.getDatabase()` builds its own destructive instance
  beside the Hilt one. Nothing on `develop` calls it, but the unmerged AppFunctions work does.

### Dead-code candidates (17 files, about 2,600 lines)

| Platform | File | Lines | Decision |
|---|---|---|---|
| iOS | `Header.swift`, `Footer.swift`, `MainContent.swift` | 66 | Delete |
| iOS | `Common/ViewModels/VoiceRecordingState.swift` | 45 | Delete |
| iOS | `SiriKit/AddToSiriDelegate.swift`, `SiriKit/ShortcutsManager.swift` | 308 | Owner: Siri roadmap |
| iOS | `Views/SettingsView.swift` | 235 | Owner: wire up or delete |
| iOS | `Views/Components/AppHeaderCard.swift`, `ExpenseRowView.swift` | 191 | Adopt to remove duplication, else delete |
| iOS | `Utils/JSONLoader.swift` (used only by tests) | 409 | Move to a test target or delete |
| Android | `ui/expenses/ExpenseListScreen.kt`, `ui/components/FloatingVoiceButton.kt` | 375 | Delete |
| Android | `ui/voice/VoiceExpenseActivity.kt` (not in manifest) | 190 | Delete |
| Android | `ui/settings/SettingsScreen.kt` | 371 | Owner: wire up or delete |
| Android | `data/dao/UserDao.kt`, `data/model/User.kt` (not in the database) | 104 | Delete with the Settings decision |
| Android | `voice/ShortcutsManager.kt` (provided in `VoiceModule`, never injected) | 274 | Owner: assistant roadmap |

### Repository clutter

`android/gradle-8.2/` (248 tracked files, 136 MB on disk) beside a wrapper; two `*.kt.disabled`
tests; two root scripts duplicated in `scripts/`; a superseded hook installer and template; 82
tracked Markdown files (about 34,000 lines, before this plan) including seven byte-identical pairs;
`shared/test-data/error-scenarios.json` is not valid JSON; `.claude/settings.local.json` is tracked
although ignored.

## Target architecture

```text
Android                                  iOS
:app                 composition         JustSpent (app)       composition, intents
:feature:expenses    list, edit, tabs    FeatureExpenses
:feature:onboarding                      FeatureOnboarding
:feature:assistant   AppFunctions, links (app target + intent extension if kept)
:core:designsystem   theme, components   DesignSystem
:core:voice          speech, permissions Voice
:core:data           repository, prefs   Persistence           Core Data, repository
:core:database       Room, migrations
:core:domain         parsing, filters    Domain                Foundation only
:core:model          pure Kotlin types
```

Rules: features never depend on features; only `app` composes them; `model` and `domain` have no
platform imports; only the data layer touches the database; assistant entry points use the same
repository as the UI; both platforms test parsing against the same `shared/` cases.

On iOS the modules are targets of one local Swift package, `ios/JustSpentKit`.

## Success measures

| Measure | Now | Target |
|---|---|---|
| Signing follow-up | open | closed |
| Layer violations | 11 | 0 |
| Files over 300 lines | 11 | 0 |
| Test files outside every target | 18 | 0 |
| Dead-code candidates | 17 files | 0 undecided |
| Tracked Markdown files | 82 | 20 or fewer |
| `known-debt.txt` entries | 1 | 0 |
| Android Gradle modules | 1 | 9–10 |

## Phases

Critical path: 0 → 1 → 2 → (4 Android, 5 iOS) → 6. Phase 3 can run alongside 2. After Phase 2 the
two platform tracks are independent and may run in separate worktrees.

### Phase 0: Safety and baseline

| Item | Work | Verification |
|---|---|---|
| P0.1 | Owner completes the signing follow-up: upload key, `ANDROID_KEYSTORE_*` secrets, `main` | New key signs a release build |
| P0.2 | Owner closes the merge gaps: require the Android unit job on `develop`, add a ruleset for `main`, remove `auto-merge.yml` from `main` | Rulesets read back; a draft PR to `main` queues nothing |
| P0.3 | Rebase the unmerged AppFunctions work (Kotlin 2.0.21, AGP 8.10, compileSdk 36, alpha library) onto `develop`, or park it. It must use the repository, not `getDatabase()` | Android unit gate; needs a Gradle download; assistant-logged expense appears in the UI on an emulator |
| P0.4 | Export the Room schema, remove both destructive fallbacks and `getDatabase()`, add a migration test harness | Test proving data survives an upgrade |
| P0.5 | Repair `error-scenarios.json`; untrack `.claude/settings.local.json` | Hygiene gate with the debt line removed |
| P0.7 | Make iOS CI fail when `xcodebuild` fails (`pipefail`) and pick a Simulator the runner has, in one change | A deliberately failing iOS test turns the job red; real test counts appear in the log |
| P0.6 | Record baselines (Android unit and UI, iOS unit and UI) and fix the coverage report | Counts and failures written into `KNOWN_ISSUES.md` |

Baseline so far: on 2026-12-08 the compiled iOS unit target passed through `check.sh` on a
disposable Simulator (177 test cases passed, 0 failed). Android and both UI suites were not run
locally.

Exit: U1–U3, U6 and U7 closed, all four baselines recorded. `BLOCKED` while the key is not replaced.
Risk: Play upload-key reset takes days; P0.7 may turn the required iOS check red until tests really pass, so land it with its Simulator fix and expect to triage newly visible failures. Rollback: P0.4 and P0.5 are independent reverts.

### Phase 1: Remove dead weight

| Item | Work | Verification |
|---|---|---|
| P1.1 | Triage `ios/JustSpentTests/` and `ios/JustSpentUITests/`: move still-valid tests into the compiled targets, delete duplicates and obsolete ones, list each decision | Executed test count rises; no file outside a target |
| P1.2 | Owner decides Siri: create an intent extension target, or move to App Intents, or delete `IntentHandler.swift` and unused Siri files | Siri runtime proof if kept |
| P1.3 | Delete confirmed dead code, one platform per PR; decide both Settings screens | Platform full gate |
| P1.4 | Untrack `android/gradle-8.2/`, disabled tests, duplicate and superseded scripts, empty synced folders in the Xcode project | Clean clone builds both platforms |
| P1.5 | Consolidate docs to README, AGENTS, CLAUDE, architecture, data models, UI spec, testing, deployment, voice guides; move the rest to `archive/` or delete | Link check; no duplicate basenames outside READMEs |

Non-goals: behavior changes. Gate: `REWORK` if any test count drops without a listed reason.

### Phase 2: Create seams inside the current modules

| Item | Work | Verification |
|---|---|---|
| P2.1 | Android: separate the Room entity and converters from the domain model | Migration test; violations drop by 3 |
| P2.2 | Android: parsing (`NumberPhraseParser`, `VoiceCurrencyDetector`, command processing) becomes Android-free `domain` code with decimal amounts | Characterization tests first, then precision cases |
| P2.3 | iOS: fetching, deleting and saving move from the five view files to `ExpenseListViewModel` and `ExpenseRepository` | Violations drop by 8; add, edit and delete runtime smoke |
| P2.4 | iOS: decimal amounts through parser and intents | Parser precision tests |
| P2.5 | Split `ExpenseListWithVoiceScreen`, `CurrencyExpenseListScreen`, `VoiceDeepLinkActivity`, `ContentView`; keep one voice dialog and one set of state composables | UI suite; oversize list shrinks |
| P2.6 | Split `VoiceRecordingManager`, remaining oversize files; remove sensitive release logging | Unit gate and voice runtime proof |

Exit: zero layer violations; baseline re-recorded. Gate: `REWORK` if a split changes behavior.

### Phase 3: One cross-platform contract

| Item | Work | Verification |
|---|---|---|
| P3.1 | Define shared voice-parsing cases in `shared/test-data/voice-test-data.json`; both platforms run all of them | Same case count on both; differences listed and decided |
| P3.2 | Same for currency formatting and localization keys; prune unused shared files | Consistency tests on both |

### Phase 4: Android modules

| Item | Work | Verification |
|---|---|---|
| P4.0 | Spike: version catalog plus convention plugins; Hilt and AppFunctions KSP aggregation across modules | Throwaway branch; written `GO`/`BLOCKED` |
| P4.1 | Extract `:core:model`, then `:core:domain` as pure Kotlin | Compiles without the Android plugin |
| P4.2 | `:core:database`, `:core:data` | Migration and repository tests |
| P4.3 | `:core:designsystem`, `:core:voice` | UI suite |
| P4.4 | `:feature:expenses`, `:feature:onboarding`, `:feature:assistant` | UI suite; deep link and AppFunction runtime proof |
| P4.5 | `:app` reduced to composition; module-aware gate in `check.sh` | Dependency rules enforced by Gradle |

One module per PR, leaf first. Rollback: revert the single extraction.

### Phase 5: iOS Swift package

| Item | Work | Verification |
|---|---|---|
| P5.0 | Spike: Core Data model and generated classes inside a package; `shared/` JSON as package resources | App reads an existing store without loss; written `GO`/`BLOCKED` |
| P5.1 | `Domain` target and its tests | `swift test` without a Simulator |
| P5.2 | `Persistence` | Existing-store upgrade test |
| P5.3 | `DesignSystem`, `Voice` | Unit gate and microphone runtime proof |
| P5.4 | `FeatureExpenses`, `FeatureOnboarding`; app target composes | UI suite; Siri or intent proof if kept |

If P5.0 is `BLOCKED`, keep persistence in the app target and package only `Domain` and
`DesignSystem`.

### Phase 6: Lock it in

| Item | Work | Verification |
|---|---|---|
| P6.1 | CI runs the same `check.sh` gates and the PR validators; drop obsolete workflows and scripts | CI green on a PR |
| P6.2 | Require the review record and conversation resolution in the rulesets | Verified in repository settings (owner) |
| P6.3 | Empty `known-debt.txt` and `baseline.json`; refresh architecture docs and the graph | Hygiene gate |

## Risk register

| Risk | Mitigation |
|---|---|
| Moves silently change behavior | Characterization tests first; moves and edits in separate commits |
| Existing users lose data | P0.4 before any entity move; upgrade tests in P4.2 and P5.2 |
| UI suites are slow or flaky, tempting skips | Baseline in P0.6; flake is recorded, never counted as pass |
| Alpha AppFunctions library blocks modularization | Isolated in `:feature:assistant`; P4.0 spike |
| Large plan stalls | Every item is a mergeable PR; stopping after Phase 2 still leaves a much better repository |

## Owner decisions needed

1. The signing follow-up (P0.1).
2. Required checks and protection for `main` (P0.2).
3. Siri: extension target, App Intents, or remove (P1.2).
4. Settings screens and the unused Android shortcuts manager: ship or delete (P1.3).

## First work package

P0.1 and P0.2 are the owner's. The first item an agent can start is **P0.4**.
