---
name: plan-just-spent-work-package
description: Create a concise, source-bound Just Spent work order from the work queue, modularization plan and relevant specs. Use when the user asks what to do next or explicitly requests a plan; do not delay clear implementation.
---

# Plan a Just Spent Work Package

Produce one compact read-only work order.

## Read minimal sources

1. `git status --short --branch`, then `AGENTS.md`.
2. `docs/plans/WORK_QUEUE.md`: the first item that is `ready` and whose dependencies are done.
3. Only that item's phase in `docs/plans/MODULARIZATION_PLAN.md`.
4. Only the directly relevant spec, such as `docs/data-models-spec.md`,
   `docs/ui-design-spec.md`, `docs/ios-siri-integration.md` or
   `docs/android-assistant-integration.md`. Older status, summary and archive files are history,
   not authority.
5. `python3 -B scripts/architecture/depgraph.py report` when the item moves or splits code.
6. `git hash-object` for every source used.

## Keep planning non-blocking

Do not edit, install hooks, run builds or tests, access GitHub or start agents. Preserve sticky
constraints. If implementation is already clearly requested, return control. Surface only a
decision that materially changes scope, architecture, proof, credentials, deployment or lifecycle.

## Return this form, under 500 words

```text
Work package:
Current state:
Objective:
Requirement sources:
Source digests:
In scope:
Out of scope:
Affected surfaces:
Likely files/modules:
Tests to write or confirm first:
Mode: Fast | Standard | Release
Targeted verification:
Release-only deferred gates:
Proof limits:
Authority mode: READ_ONLY | PROOF_FIRST | IMPLEMENTATION
Edits / Commit / Push / PR / Merge authorized: YES/NO each
Current blockers:
Blocking decision: none | one concise decision
Next action:
```

The work order holds while all digests match; refresh only what changed.
