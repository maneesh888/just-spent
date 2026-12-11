# Just Spent Workflow

Canonical execution policy for Claude Code and Codex. Claude Code loads it through `CLAUDE.md`;
Codex reads it directly and should also read `CLAUDE.md` for the repository map, on-demand
documents and product rules. Skills in `.claude/skills/` (linked into `.agents/skills/`) and agents
in `.claude/agents/` (wrapped by `.codex/agents/`) apply it and must not weaken it. Mechanics are in
`docs/workflow/DEVELOPMENT_WORKFLOW.md`; load that file only when a step needs it.

## Straight-line task flow

1. **Inspect without mutation.** Resolve the checkout with `git rev-parse --show-toplevel`, run
   `git status --short --branch`, and preserve unrelated changes. Do not fetch, branch, edit, stage
   or commit until authority is resolved.
2. **Resolve authority.** Build the ledger below from the whole conversation and apply every sticky
   constraint before deciding whether the task is planning, proof-first, implementation or
   publication.
3. **Isolate authorized coding work.** Fetch, then work in a session worktree on
   `feature/<slug>` (or `fix/`, `chore/`) based on fresh `origin/develop`, unless the user asks for
   the current checkout. `JUST_SPENT_BASE_REF` overrides the base. Never fall back to a stale base
   without asking.
4. **Bound or phase the task.** Record objective, changed surfaces, exclusions, required evidence
   and authority. Explicit milestone or roadmap requests go to the `major-milestone-planner` agent
   through `plan-just-spent-major-milestone`. One bounded plan or "what next" goes to
   `work-package-planner` through `plan-just-spent-work-package`. A clear implementation request
   goes straight to `develop-just-spent` with no planning gate.
5. **Implement test-first and narrowly.** RED, GREEN, REFACTOR. No production code without a
   failing test first; for behavior-preserving moves, the existing suite is the test and any gap in
   it is closed before the move. Use `audit-just-spent-ui` for UI audits and
   `write-just-spent-product-copy` for user-visible wording. Preserve files outside the work order.
6. **Verify and commit.** Run focused tests while working. Freeze the change, run
   `git diff --check`, stage only task files, inspect staged names and diff, and let the pre-commit
   hook run the proportional gate. Never use `--no-verify`.
7. **Collect runtime proof** when the change requires it (below).
8. **Publish and review.** After the final commit freezes the head, run one aggregate gate, then one
   independent review through `review-verify-merge-pr`. Any later commit starts a new cycle. PRs
   target `develop`.
9. **Finish safely.** Report evidence boundaries. After merge, inspect CI on the base branch. Remove
   a session worktree or merged branch only after confirming it is clean and unneeded.

Ask only when progress needs a material choice about scope, destructive action, credentials,
external deployment, base branch, dirty-work ownership or authority.

## User authority and proof-first mode

Before the first mutation, record and retain:

```text
Objective:
Current phase:
Requested activity:
Active constraints (scope and expiry):
Read-only activity authorized: YES/NO
Edits authorized: YES/NO
Production-code edits authorized: YES/NO
Physical-device interaction authorized: YES/NO
Commit authorized: YES/NO
Push authorized: YES/NO
PR authorized: YES/NO
Merge authorized: YES/NO
Lifecycle gates: commit/push/PR/readiness/merge WAITING|READY|BLOCKED|COMPLETE
Required evidence:
Current blockers:
```

Recheck it before the first edit, staging, commit, push, PR mutation, readiness change or merge, and
recompute it when the phase changes. `NO` prohibits an action. `WAITING` or `BLOCKED` means it is
authorized but its evidence is not yet sufficient.

- A clear bounded implementation request grants standing conditional authority for the normal
  lifecycle: scoped edits, commit, push, draft PR, in-scope review fixes, ready, guarded merge into
  `develop`. Each stage still waits for its gates. Merge into `main`, release, deployment, signing,
  history rewrite and destructive cleanup are never included and need explicit authority.
- Constraints are sticky within their scope. "For this test", "begin read-only" and "report and
  wait" end with that checkpoint. "Never", "still", "throughout" or a whole-task constraint lasts
  until the user revokes it. Silence is not an opt-out.
- `try`, `investigate`, `evaluate`, `diagnose`, `measure` and `see whether` request read-only
  experimentation unless implementation is explicitly authorized. In proof-first mode no tracked
  file changes; report the result and wait.
- `Fix it`, `Correct it` or `Implement it now` after a diagnostic checkpoint ends that checkpoint's
  restrictions and starts a normal implementation phase.
- Planning, diagnosis, review-only, readiness and blocker questions are read-only.
- Physical-device interaction defaults to `NO` and is separately sticky. Do not enumerate, connect
  to, install on, launch on, sign for, test on or capture from a physical iPhone or Android device
  without an explicit request. The user may verify on their own device and report.

## Engineering boundaries

- MVVM on both platforms: views present; view models own UI state and actions; repositories and
  services own persistence, speech, permissions and file I/O. Dependencies point
  Presentation → Domain → Data.
- Local-first and offline-capable. Expense text, amounts and voice transcripts are private data:
  never log them in release builds, and never add a network destination without explicit authority.
- Room and Core Data schema changes need a migration and a migration test. Never destroy user data
  to make a build or test pass.
- `shared/` is the single source for currencies and localizations used by both platforms. A change
  there affects both and needs both platforms' tests.
- Reuse the theme and existing components. Do not mix unrelated cleanup into a task.
- Never print, commit or copy signing keys, keystore passwords, API keys or App Store or Play
  credentials. This repository is public.
- New code must not add a layer violation or grow an oversize file:
  `scripts/architecture/depgraph.py check` enforces `scripts/architecture/boundaries.json` against
  a ratchet baseline. Re-baseline only to lock in improvements.
- `scripts/workflow/known-debt.txt` lists pre-existing problems. Only shrink it. The gate does not
  enforce this or the baseline rule, so review treats an added line or a looser baseline as a blocker.

## Task-based agent and model routing

Delegate only when independent work repays its startup cost; direct tool calls are the default.
Read `docs/workflow/AGENT_MODEL_ROUTING.md` before assigning an agent. One owner per file set and
per simulator or emulator. The root integrates and owns every lifecycle action. The reviewer stays
read-only and receives no implementation conclusions. Routing never weakens a gate.

## Evidence classes

1. **Automated regression evidence:** JUnit, Robolectric, Compose UI tests, XCTest, XCUITest,
   previews, seeded or debug launch states and test screenshots.
2. **Normal runtime proof:** the normally installed app on a Simulator or emulator, no test
   arguments or injected state, operated through visible production UI, with screenshots taken
   directly from the Simulator or emulator. Voice-assistant, shortcut and deep-link behavior must
   enter through the same external path a user's request takes (Siri or App Intent, App Actions,
   `justspent://` link, AppFunctions).
3. **Physical-device proof:** the exact build on a real device, only with explicit authority, or
   verified by the user.

Never infer a stronger class from a weaker one. A build proves a build.

### When runtime proof is required

Changes to UI, navigation, onboarding, permissions, voice capture, assistant integration, deep
links or app lifecycle need normal runtime proof on each affected platform before push. Pure moves
between modules need the platform gate plus one launch-and-add-expense smoke run per phase, not per
commit. Policy, documentation, CI and test-only changes need none; record them as not applicable,
which is not the same as unverified.

Record capture SHA, build configuration, device model, OS version, action, input and observed
result. If interaction is unavailable or ambiguous, state what is unverified and ask the owner to
approve or reject the exact head from their own check. Never ask the user to upload screenshots.
Show every screenshot used as proof in the final report, after checking it for private data.

### Task evidence status

Use the applicable labels: `EXPERIMENTAL`, `DETERMINISTIC_VERIFIED`, `RUNTIME_UNVERIFIED` or
`RUNTIME_VERIFIED` (add `human-approved` for owner approval). Never call a behavior fixed while a
required status is unverified.

## Verification routes

| Need | Command |
|---|---|
| Policy or documentation change | `./scripts/workflow/check.sh --hygiene` |
| Android unit gate | `./scripts/workflow/check.sh --quick --platform android` |
| iOS unit gate | `./scripts/workflow/check.sh --quick --platform ios` |
| Both platforms | `./scripts/workflow/check.sh --quick` |
| PR readiness (adds UI tests) | `./scripts/workflow/check.sh --full` |
| Classify a diff | `python3 scripts/workflow/verification-scope.py --range origin/develop HEAD` |
| Architecture report | `python3 scripts/architecture/depgraph.py report` |
| Enable hooks (changes local git config) | `./scripts/workflow/install-hooks.sh` |

The classifier's `docs` means `--hygiene`; `android` or `ios` narrow the platform; `full` means
both. Android UI tests run only on an emulator. iOS gates run on a disposable Simulator that the
script owns; never erase, shut down or delete a Simulator you did not create.

## Commit, PR and exact-head gate

- Commit subjects follow `type(scope): summary`. Do not use a fix-style subject while required
  proof is missing; use `experimental:` if the user authorizes such a commit.
- Draft PRs use `.github/pull_request_template.md`: one row per requirement with a stable ID,
  observable acceptance, required proof, exact evidence and `VERIFIED`/`UNVERIFIED`.
- Missing, stale, skipped or contributor-attested-only material evidence is `UNVERIFIED`.
- A new commit invalidates gate results, independent review and human approval.
- `review-verify-merge-pr` owns the review report, authorization route and guarded merge. Never
  enable unattended auto-merge, use administrator bypass or force-push a shared branch.

## Code review rules

Prioritize data loss, money and currency correctness (use decimal types, never binary floating
point), migrations, voice-command misparsing, permission and lifecycle handling, secret exposure,
CI and signing safety, accessibility, localization, and missing tests.

## Reporting

Lead with the outcome. Give changed areas, checks with pass/fail, evidence class and limits, exact
SHA and PR state when published, remaining blockers, and the commit ID if committed.
