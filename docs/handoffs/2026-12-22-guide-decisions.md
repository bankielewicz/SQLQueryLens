# Decision record: diagnostic guide and R2 plan

This record covers the project owner's answers to the open questions in the [research record](2026-12-21-diagnostic-guide.md), and one correction to the plan. It completes no backlog task.

| Field | Recorded value |
| --- | --- |
| Date and role | 22 December 2026, local time. Claude Code, documentation and planning. |
| Decisions by | Project owner |
| Result | [SHA-256 inventory](2026-12-22-guide-decisions.sha256) |

## Decisions

| Question | Answer | What it does not settle |
| --- | --- | --- |
| Use the 25 edge cases as a starting list? | Yes. Query Analyzer suggests the cases for each query and the user confirms them. A case becomes required only after its example has been run on the test lab. | The verdict names, the speed target and the number of pairs |
| Add availability groups, virtual machine hosts and application servers? | Yes, after Phase 1, starting with files that an administrator supplies | The phase, the requirements and the estimate |
| Can a DBA review the guide? | Yes, before any entry becomes a product rule | Who does it. The entry numbers (DG) are not approved as rule IDs. |
| Add the missing SSMS prerequisite to the R2 screens? | Yes | Two R3 tasks with the same gap. See the open items. |

## What changed

- [PRD](../PRD.md): scope limits (page 3), a new section on required edge cases (page 15), a note under the phase table (page 25), and the decision tables (page 29).
- [Diagnostic guide](../diagnostics/README.md): status, scope decisions and the [starting list](../diagnostics/rewrite-checks.md#starting-list-of-edge-cases). No claim or source changed.
- [DBA review sheet](../diagnostics/review.md): new. It names the statements in each entry that have no source, and puts the entries that R1 needs first.
- [U32](../../backlog/items/U32.md), [U37](../../backlog/items/U37.md) and [F01](../../backlog/items/F01.md), with their CSV rows: tasks U32.3 and U37.3 now need F01.5. Sprints, slots and planned days are unchanged.
- `README.md` and `CLAUDE.md`: one line each about the guide.

## Checks

| Check | Result |
| --- | --- |
| `py -3 tools/check_plan.py` | PASS. Plan consistency only. |
| Dependency lines on all 51 cards compared with the CSVs | PASS. The checker does not read these lines. |
| `plan.py` for U32.3 and U37.3 | PASS. Both are now blocked by F01.5. |
| Guide rebuilt from its sources | PASS. Every cited claim still resolves. |
| Build and tests | NOT_RUN. No code changed for these decisions. |
| Edge-case examples in SQL Server | NOT_RUN. No test lab exists yet (F02). |

## Open items

1. **Two pieces of approved work have no task or estimate:** suggesting the edge cases for a query, and running the 25 examples on the lab. Plan them before U32 starts.
2. **DBA review:** Part 1 of the sheet is needed before U19, in sprint 4. Choose the rule IDs at the same time.
3. **U10.3 and U15.3 (R3)** also build screens without F01 before them. They were outside this request and are unchanged.
4. **Before P2:** Choose a phase for the new scope, then write its requirements and estimate it.
5. **A "what to ask for" list in findings** is still only a proposal.

Earlier inventories no longer match the files changed here. This is expected. It includes the PRD line in the [drawing record](2026-12-22-r2-edge-cases.md) from the same day, because the PRD changed again for these decisions.
