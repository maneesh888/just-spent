---
name: plan-just-spent-major-milestone
description: Create a read-only, source-bound Just Spent roadmap for an explicitly requested major milestone or multi-phase cross-cutting effort. Keep ordinary bounded tasks on the work-package planner.
---

# Plan a Just Spent Major Milestone

Produce a phased roadmap executable as a sequence of bounded work packages. Remain read-only.

## Select this route narrowly

Use only for an explicit milestone, roadmap or multi-phase request, or planning that crosses
several independently verifiable subsystems or releases. Never insert it before ordinary
implementation.

## Sources

Read `AGENTS.md`, `docs/plans/WORK_QUEUE.md`, `docs/plans/MODULARIZATION_PLAN.md`,
`docs/just-spent-master-plan.md` and only the directly relevant specs. Run
`python3 -B scripts/architecture/depgraph.py report` for current structure. State conflicts between
documents and code; the code wins as evidence of current behavior. Record `git hash-object` per
source.

## Roadmap

Work backward from the outcome. Prefer 3–8 phases. Each phase has: objective and outcome;
deliverables and surfaces; dependencies and entry criteria; non-goals; deterministic verification;
runtime or device evidence only where applicable; exit criteria with a `GO`, `REWORK` or `BLOCKED`
gate; risks and rollback. Separate the critical path from parallel work. Put uncertain
architecture behind an early spike. Publication, merge to `main`, deployment, history rewrite and
destructive cleanup are explicit later gates that a plan does not authorize.

## Return this form, normally under 2,000 words

```text
Major milestone:
Outcome and success measures:
Current state:
Assumptions and source conflicts:
Requirement sources and digests:
In scope / Out of scope:
Critical path:
Parallel work:
Phase N — <name>: objective, deliverables, entry, non-goals, verification, exit, gate, risks
Cross-phase proof and release gates:
Risk register:
Milestone completion criteria:
Authority mode and authorized actions:
First bounded work package:
Next action:
```

End with the first work package for `develop-just-spent`. Do not implement it.
