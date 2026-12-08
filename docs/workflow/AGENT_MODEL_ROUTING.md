# Agent Model Routing

Selects development assistants for plan usage. `AGENTS.md` keeps authority over permissions,
evidence and publication.

## Smallest adequate assignment

Use direct tools for a search, a command or a small edit. An agent starts cold and re-derives
context, so spawn one only for a substantial independent assignment. Parallel agents reduce elapsed
time and usually raise total usage.

| Task | Default model | Escalate when |
|---|---|---|
| Locate files or symbols; extract bounded facts | `haiku` | Sources conflict or a design conclusion is needed |
| Run a prescribed test command and report counts, failures, skips, exit status | `haiku` | Unexpected or flaky result |
| Scoped implementation, test design, localized diagnosis | `sonnet` | Cross-layer behavior, repeated failure |
| One work order | `sonnet` (`work-package-planner`) | Material architecture uncertainty |
| Milestone roadmap, migrations, security, ambiguous acceptance | `opus` | Uncertainty remains: report it |
| Independent exact-head review | `opus` (`pr-reviewer`, fresh) | Never downgraded to save usage |

Model names are Claude Code's. In Codex, read `haiku`, `sonnet` and `opus` as its lightweight,
workhorse and frontier tiers.

If a model is unavailable, use the closest capable one and record the substitution. Do not change
global configuration.

## Handoff packet

Objective and observable acceptance; worktree and revision; relevant paths and instructions;
authority constraints and exclusions; owned files and resources; permitted commands; required
evidence and return format. Do not forward the conversation, logs, secrets or large test output.

Editing agents change only named files and do not stage, commit, push or touch PRs. One owner per
file set, simulator or emulator. At most two concurrent workers by default. Do not edit files while
a gate is testing them.

## Evidence

A lightweight agent returns unexpected failures with the evidence and open question; it does not
retry repeatedly, widen scope or edit expectations. A summary is not inspection: screenshot
acceptance needs the image looked at. Model strength never relaxes a gate.
