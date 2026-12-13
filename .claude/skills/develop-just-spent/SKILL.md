---
name: develop-just-spent
description: Execute bounded Just Spent implementation, testing, documentation, CI, voice-integration, refactoring and release-hardening work through the repository's canonical workflow.
---

# Develop Just Spent

`AGENTS.md` is the execution policy. This is the compact loop; do not copy or weaken its authority,
evidence, secret, simulator, git or review rules here.

## Enter the task

1. Resolve the repository root, inspect status without mutation, and read `AGENTS.md`.
2. Build the authority ledger. Recompute it at phase changes and before each state change.
3. Keep one checkpoint: objective, changed surfaces, exclusions, required evidence, gate state.
4. Use an isolated worktree from `origin/develop` when edits are authorized.
5. Proceed directly for a bounded implementation. Plan only when the user asks.
6. If the task is a modularization step, read only its phase in
   `docs/plans/MODULARIZATION_PLAN.md` and its row in `docs/plans/WORK_QUEUE.md`.

## Implement

1. Write or identify the failing test first. For a behavior-preserving move, run the covering suite
   green before touching anything and add characterization tests where it does not cover the code.
2. Keep edits inside the checkpoint. Follow the engineering boundaries in `AGENTS.md`.
3. Move code and change behavior in separate commits.
4. Run only affected tests while iterating. iOS: new files must belong to a target; a file outside
   every target compiles nowhere and tests nothing.
5. Run `python3 scripts/architecture/depgraph.py check`. If a step fixes baselined debt, run
   `depgraph.py baseline` and include the smaller baseline in the same commit.

## Freeze and verify

1. Run `git diff --check`, inspect the intended diff, stage only task files, inspect staged names
   and content.
2. Let the pre-commit hook run the proportional gate. If hooks are not installed, run the matching
   `./scripts/workflow/check.sh` command from `AGENTS.md` yourself and say so.
3. After the final commit, run one aggregate gate for the classified scope, then required runtime
   proof, then one independent review through `review-verify-merge-pr`.
4. Any later edit invalidates exact-head evidence.

A known flaky test is not a pass. Record the failure, rerun once, and report both results.

## Handoff

Update the item's status in `docs/plans/WORK_QUEUE.md` in the same PR. Report branch, changed
areas, checks, evidence class, proof gaps, exact head, PR state and commit ID.
