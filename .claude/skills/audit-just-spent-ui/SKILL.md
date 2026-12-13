---
name: audit-just-spent-ui
description: Audit Just Spent SwiftUI and Compose screens and journeys for source-evidenced layout, interaction, accessibility, state, navigation, theme, parity and MVVM risks. Wording goes to the product-copy skill; fixes go to the development skill.
---

# Audit Just Spent UI

Find defects without confusing source inspection with rendered or runtime acceptance. Read-only.

## Scope and limits

Read `AGENTS.md`. Name the surface, journey, user task and platforms. State the evidence ceiling:
source, previews, tests and accessibility metadata never prove the rendered product.

## Trace production, not declarations

1. Find the entry point and the reachable call site. This repository has screens that nothing
   presents and files that no target compiles; check
   `python3 -B scripts/architecture/depgraph.py report` and Xcode target membership before judging
   a view.
2. Follow navigation, sheets, bindings, permissions, speech callbacks, deep links, assistant
   handoffs and lifecycle returns.
3. Trace each material control to its action and observable state change.
4. Enumerate reachable states: empty, loading, recording, processing, confirmation, success,
   parse failure, permission denied, offline recognizer, single versus multiple currencies,
   destructive confirmation and recovery.

## Check

- Layout: safe areas, scrolling, floating action button overlap, Dynamic Type and font scale, long
  merchants and large amounts, small screens, localization and right-to-left.
- Interaction: enabled state matches action; duplicate submission; cancellation; stale state.
- Accessibility: names, roles, focus order, announcements, color-only meaning, target size.
- Money: currency symbol, decimals and grouping match the locale and the stored currency.
- Theme and architecture: existing tokens and components; no persistence or speech work in views.
- Parity: where iOS and Android show the same concept, report unintended differences.

## Classify each finding with exactly one label

`confirmed from code` · `likely visual risk` · `requires simulator verification`

Severity is independent: Critical (blocks a core journey or loses data), High, Medium, Low.

## Deliver

```text
Scope and user task:
Journey:
Evidence reviewed and boundary:
| ID | Severity | Classification | Platform / surface / state | Source path:line | User impact | Recommendation | Required verification |
Continuity and parity findings:
Coverage gaps:
Wording handoff:
```

"No source-supported findings in scope" never means the UI is correct. Fixes need a new
implementation request through `develop-just-spent`, bounded to the agreed finding IDs.
