# Just Spent

Voice-first personal expense tracker. iOS (Swift, SwiftUI, Core Data) and Android (Kotlin,
Compose, Room). Local-first and offline-capable.

@AGENTS.md

## Where things are

```text
ios/JustSpent/JustSpent/            app sources
ios/JustSpent/JustSpentTests/       compiled unit tests (ios/JustSpentTests/ is NOT compiled)
ios/JustSpent/JustSpentUITests/     compiled UI tests
android/app/src/main/java/com/justspent/expense/
shared/                             currencies, localizations, test data
scripts/workflow/                   gates, hooks support, PR validators
scripts/architecture/               dependency report and ratchet
docs/plans/                         work queue and modularization plan
```

## Load on demand

| Task | Read |
|---|---|
| Product roadmap | `docs/just-spent-master-plan.md` |
| What is next, cleanup, modularization | `docs/plans/WORK_QUEUE.md`, then the item's phase in `docs/plans/MODULARIZATION_PLAN.md` |
| Gate, hooks, simulators, runtime smoke | `docs/workflow/DEVELOPMENT_WORKFLOW.md` |
| Assigning agents | `docs/workflow/AGENT_MODEL_ROUTING.md` |
| Data models and schemas | `docs/data-models-spec.md` |
| UI, tokens, multi-currency | `docs/ui-design-spec.md`, `docs/REUSABLE-COMPONENTS.md` |
| Tests | `docs/TESTING-GUIDE.md`, `KNOWN_ISSUES.md` |
| Voice assistants | `docs/ios-siri-integration.md`, `docs/android-assistant-integration.md` |
| Deployment | `docs/DEPLOYMENT-README.md` |

Older status and summary documents may be stale; the code and the work queue win.

## Product rules

- One currency shows a simple list; several show tabs. The default comes from the device locale.
- Voice currency words select the currency ("50 dirhams" is AED).
- 80% or better coverage of changed code; test-driven development is mandatory.
