---
name: review-verify-merge-pr
description: Independently review a Just Spent pull request and verify exact-head readiness. Use for PR review and for implementation lifecycles reaching guarded readiness and merge; honor draft or merge opt-outs.
---

# Review, Verify and Safely Merge a Just Spent PR

Bind every conclusion and state change to one exact head.

## Authority

Review and readiness questions are read-only. A bounded implementation request carries the
lifecycle through guarded merge into `develop`, subject to the ledger in `AGENTS.md`. Only the root
fixes, commits, pushes, changes PR state or merges. Merge to `main`, deployment and physical-device
interaction need separate explicit authority. Never bypass protection, hooks, scans, checks or
findings.

## Establish the target

Resolve PR number, base, full head SHA, draft state, changed files, mergeability, reviews,
unresolved threads and checks. Use a clean worktree at that head. A head change invalidates local,
CI, runtime, review and human-approval evidence.

## Neutral packet

Include PR identity, base, head; every requirement with a stable ID and durable source; one
observable acceptance and required proof type each; changed files and diff; verification results
with their limits; and only explicitly authorized out-of-scope items. One requirement per row. Do
not include expected findings, secrets, raw logs or private expense data.

## Review and verify

1. Start the `pr-reviewer` agent fresh with only the packet, SHA, diff and source paths. Never fork
   the implementation conversation into it.
2. Classify the range with `scripts/workflow/verification-scope.py --range <base> <head>` and run
   the matching `scripts/workflow/check.sh` on the clean head: `docs` → `--hygiene`; `android` or
   `ios` → `--full --platform <it>`; `full` → `--full`.
3. Confirm normal runtime proof for each requirement that needs it.
4. Treat correctness, security, data-loss, migration, signing, missing-material-test and
   false-evidence findings as blockers.
5. Post the report as a GitHub `COMMENTED` review, never an approval. Link it in the PR body field
   `Independent review evidence`. A newer same-head report supersedes older ones.
6. Validate before readiness and again before merge, with `HEAD_SHA`, `PR_URL` and the current
   `PR_BODY` in the environment: `scripts/workflow/validate-pr-requirements.sh`, and
   `scripts/workflow/validate-pr-review-record.sh` with `REVIEWS_JSON_FILE` holding
   `gh api repos/{owner}/{repo}/pulls/<n>/reviews`.

## Readiness gate

All of: current brief and ledger for the full SHA; reviewed SHA equals GitHub's head; classified
gate passed on it; required runtime proof, or explicit owner approval of that SHA with the gap
disclosed; linked review; no unresolved thread or requested change; no secret or generated
artifact in the diff; no conflict; required GitHub checks successful (`gh pr checks <n>
--required`, plus any non-required check that failed is explained).

Exactly one authorization route:

- **Automatic:** all rows `VERIFIED`, confidence `100%`, no blocker. Human fields `not-required`.
- **Human:** confidence `below 100%`; unverified rows stay visible; the owner explicitly approves
  this SHA. Record `Human approval evidence: explicit repository-owner approval for this exact head
  in the active agent session`. Approval accepts disclosed risk; it never bypasses failed
  checks, conflicts, secrets or protection. Otherwise keep the draft, list the gaps and stop.

## Guarded merge

Honor `keep draft` and `do not merge`. Otherwise refresh everything, mark ready, refresh again,
then:

```bash
gh pr merge <number> --squash --match-head-commit <reviewed-head-sha>
```

Do not pass `--auto`. `develop` has no workflow that enables auto-merge, but `main` still carries
`.github/workflows/auto-merge.yml`, which enables it on every non-draft PR whose head contains the
file. For such a PR, marking it ready can merge before this gate finishes: report the blocker and
leave it a draft. If auto-merge is found queued without the owner asking for it, disable it with
`gh pr merge <number> --disable-auto` and verify the PR is unmerged.

## After merge

Record URL and squash commit and inspect base-branch CI. Lead the report with blockers or state
that none remain, then head, verification, review result, checks, action taken and proof limits.
