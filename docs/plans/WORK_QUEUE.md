# Work Queue

Current authority for what is next. Details are in
[MODULARIZATION_PLAN.md](MODULARIZATION_PLAN.md). Statuses: `ready`, `waiting` (dependency),
`owner` (needs a decision or action), `in-progress`, `done`. Update the row in the PR that changes
it.

| ID | Item | Depends on | Status |
|---|---|---|---|
| P0.1 | Complete the Android signing follow-up | none | owner |
| P0.2 | Close merge-protection gaps on `develop` and `main` | none | owner |
| P0.3 | Rebase or park the unmerged AppFunctions work | none | owner |
| P0.4 | Real Room migrations, no destructive fallback, one instance | none | ready |
| P0.5 | Fix invalid JSON, untrack local settings | none | ready |
| P0.6 | Record test baselines, fix coverage report | none | ready |
| P0.7 | Make iOS CI really run and fail on iOS tests | none | ready |
| P1.1 | Rescue or delete orphaned iOS tests | P0.6 | waiting |
| P1.2 | Siri decision and cleanup | none | owner |
| P1.3 | Delete dead code, decide Settings screens | P0.6 | waiting |
| P1.4 | Untrack vendored Gradle and clutter | P0.6 | waiting |
| P1.5 | Consolidate documentation | none | ready |
| P2.1 | Separate Room entity from domain model | P0.4 | waiting |
| P2.2 | Pure Android parsing with decimal amounts | P0.6 | waiting |
| P2.3 | iOS views off persistence | P1.1 | waiting |
| P2.4 | iOS decimal amounts | P1.1 | waiting |
| P2.5 | Split god screens, remove duplicates | P2.2, P2.3 | waiting |
| P2.6 | Split remaining oversize files, audit logging | P2.5 | waiting |
| P3.1 | Shared voice-parsing contract | P2.2 | waiting |
| P3.2 | Shared currency and localization contract | P1.1 | waiting |
| P4.0 | Android modularization spike | P2.6 | waiting |
| P4.1–P4.5 | Android module extraction | P4.0 | waiting |
| P5.0 | iOS package spike | P2.6 | waiting |
| P5.1–P5.4 | iOS package extraction | P5.0 | waiting |
| P6.1–P6.3 | CI parity, required review, zero debt | P4, P5 | waiting |
