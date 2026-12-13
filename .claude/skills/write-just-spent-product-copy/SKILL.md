---
name: write-just-spent-product-copy
description: Write and review user-facing Just Spent copy across screens, voice prompts and journeys for clarity, truthfulness, accessibility, localization and consistent terms across iOS and Android.
---

# Write Just Spent Product Copy

Make value, state, consequence and next action clear. Treat each screen as a step in a journey.

## Truth first

1. Read `AGENTS.md`. An audit is read-only unless implementation is requested.
2. Trace the string to a reachable production surface and the state that produces it.
3. Describe only shipping behavior. Re-verify privacy and offline claims against code before making
   them: speech recognition and assistant services may involve the platform vendor.
4. Never market planned, unreachable or uncompiled features (check target membership for Siri).

## Sources of strings

`shared/localizations.json` and the platform localization managers. Do not hardcode a new visible
string. A change to a shared key affects both platforms and needs the localization consistency
tests on both.

## Journey and vocabulary

Map entry, current decision and exit. Keep one word per concept: expense, currency, category,
merchant, record, save, delete. The product name is "Just Spent". Voice examples must be phrases
the parser actually accepts; verify them against the parser tests.

## Lenses

- Clarity: title orients; button names its immediate effect; errors say what happened, what was
  kept and how to recover.
- Trust: permission reasons (microphone, speech), destructive effects and limits appear before
  commitment, without blame or false urgency.
- Fit and access: compact screens, font scaling, longer translations, matching spoken labels.

## States

Empty, recording, processing, confirmation, success, not understood, permission denied,
unavailable, destructive confirmation, recovery.

## Deliver

```text
Goal and audience:
Journey:
Working vocabulary:
| Screen / state | Key | Current copy | Recommended copy | Reason |
| Claim | shipping fact / verified limitation / future intent | Evidence | Decision |
Non-copy gaps:
Open decisions:
```

Give one recommendation. Implement only on request, through `develop-just-spent`.
