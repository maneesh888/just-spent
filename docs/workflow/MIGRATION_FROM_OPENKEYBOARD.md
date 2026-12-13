# Workflow Migration Record

Source: the Codex workflow in the `open-keyboard` repository, adapted for Just Spent to run in Claude Code and Codex
on 2026-12-05, then moved onto `develop` and re-measured on 2026-12-08.

## Ported

| Source | Here |
|---|---|
| `AGENTS.md` (flow, authority ledger, proof-first, evidence classes, PR gate) | `AGENTS.md`, condensed; loaded by `CLAUDE.md` |
| `.codex/agents/*.toml` | `.claude/agents/*.md`; `.codex/agents/*.toml` are thin wrappers |
| `.agents/skills/*` (six) | `.claude/skills/*`, renamed and condensed; `.agents/skills/*` link to them |
| `docs/AGENT_MODEL_ROUTING.md` | `docs/workflow/AGENT_MODEL_ROUTING.md`, mapped to haiku, sonnet, opus |
| `scripts/check.sh`, `verification-scope.py`, `secret-scan.sh`, hooks, installer | `scripts/workflow/`, `.githooks/` |
| PR template, requirement and review-record validators and their tests | `.github/pull_request_template.md`, `scripts/workflow/` |
| Work queue read by planners | `docs/plans/WORK_QUEUE.md` |

## Adapted

- Base branch is `develop`, branches are `feature/`, `fix/`, `chore/`.
- The classifier narrows by platform (`android`, `ios`) as well as docs and full.
- Pre-push runs unit gates; UI suites move to PR readiness because they are slow here.
- Keyboard-extension runtime proof became Simulator or emulator proof through real assistant,
  shortcut and deep-link entry points.
- TDD is explicit in the flow.
- New: architecture ratchet and a shrinking known-debt file.

## Not ported

| Source feature | Reason | Revisit when |
|---|---|---|
| Live gateway and model gates, live evidence privacy, live workflow | No model gateway in this app | An AI service is added |
| Semantic prompt contract submodule | Not applicable | Same |
| Verification applicability manifests | Simple platform classifier covers current needs | The classifier over-selects often |
| Resumable verification cache | Gates are not yet expensive enough to justify its trust rules | Full gate exceeds about 20 minutes routinely |
| Runtime-proof carry-forward verifier | A new capture is cheap here | Same |
| Advisory review records | No configured advisory service | One is adopted |
| Xcode MCP rules | Not part of this setup | Adopted |
| CI enforcement jobs and deploy workflow | Existing Just Spent CI was left untouched | Plan P6.1 |

## Not yet enforced

Hooks are not installed until the installer is run. GitHub does not yet run these validators or
require reviews; until P6.1 and P6.2 the PR gate is followed by the agent, not by the server.
The `develop` ruleset requires only the Android UI and iOS checks, and `main` is unprotected and
still carries `auto-merge.yml` (plan P0.2). The `pr-reviewer` agent is read-only by instruction; it
has shell access.
