# Decision record: required edge cases

This record covers one decision and the plan changes that follow from it. It completes no backlog task.

| Field | Recorded value |
| --- | --- |
| Date and role | 21 December 2026, local time. Claude Code, documentation. |
| Decision by | Project owner, approving the rule suggested in the [R2 mockup record](2026-12-21-r2-mockups.md) |
| Result | [SHA-256 inventory](2026-12-21-edge-case-rule.sha256) |

## Decision

A rewrite cannot be called correct until it has been tested on the edge cases required for its query, such as rows at midnight. Until then the verdict is Inconclusive, even if every tested result matches. A difference in any tested case is still Wrong result.

## What changed

- [PRD](../PRD.md): the verdict table and TST-03 on page 15, QA-11 on page 28, and the decision tables on page 29.
- [U33](../../backlog/items/U33.md) and its rows in `02-items.csv`, `03-tasks.csv` and `06-coverage.csv`: acceptance and tasks U33.3 to U33.5. The planned days are unchanged and were not estimated again.

## Checks

| Check | Result |
| --- | --- |
| `py -3 tools/check_plan.py` | PASS. Plan consistency only. |
| Changes compared with saved copies | PASS. Only the lines listed above differ. |
| Build and tests | NOT_RUN. No code changed. |

## Open items

- List the required edge cases, decide who chooses them for each query, and confirm the verdict names. This is due before U37 (page 29).
- The R2 drawings do not yet show which edge cases were tested or an Inconclusive result caused by a missing one.
- Setting the speed target, pair count and run limits, and deciding how a user enters several days, remain open as listed in the R2 mockup record.
- `docs/PRD.md` and the changed plan files no longer match earlier inventories from 21 December. This is expected.
