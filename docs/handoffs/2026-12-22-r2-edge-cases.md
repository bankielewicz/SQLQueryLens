# Design record: edge cases in the R2 drawings

This record covers drawings and their captions. It completes no backlog task.

| Field | Recorded value |
| --- | --- |
| Date and role | 22 December 2026, local time. Claude Code, design. |
| Requested by | Project owner: correct the R2 drawings to show the edge-case rule |
| Baseline | The [R2 mockup record](2026-12-21-r2-mockups.md) and the [edge-case rule](2026-12-21-edge-case-rule.md) |
| Result | [SHA-256 inventory](2026-12-22-r2-edge-cases.sha256) |
| Environment | Blender 5.3.1 in a separate background process |
| Reviewer | Self-review of every image. No human or accessibility review. |

## What changed

| Image | Change |
| --- | --- |
| [Correct and faster](../figures/r2-verify-pass.png) | Lists the edge cases for the query, the days that covered each one, and one case that the user removed with a reason |
| [Wrong result](../figures/r2-verify-wrong.png) | Has the same list. The text points out that both days that differ have orders at the next midnight. |
| [States](../figures/r2-verify-states.png) | Has 12 panels instead of 9. New: confirm the edge cases, remove a case, and Inconclusive because a case was not tested. |

The captions of Figures 12 to 14 on page 15 of the [PRD](../PRD.md) match. The two Verify pages are taller than before to make room for the list.

## How the list for DailySales was chosen

The [approved list and rule](../diagnostics/rewrite-checks.md#starting-list-of-edge-cases) were applied by hand to the two versions.

| Case in the drawing | Why it applies |
| --- | --- |
| Empty day | Always included |
| First and last moment of the day | Always included for a date range. The last moment also covers "Last day cut short" and "Last fraction of a second". |
| Next midnight | Version B filters on a date range |
| `NULL` amount | `Amount` is added up. The example assumes that it allows `NULL`. |
| Duplicate orders | Always included |
| Last possible date | Version B adds a day to `@Day`, which fails for 31 December 9999. The current version does not. |

The last case makes the example rewrite fail. Page 13 of the PRD already asks for a guard on that date. The drawing therefore shows the user removing the case, with the reason that the procedure will reject the date first. That guard does not exist in the example script yet.

## Checks

| Check | Result |
| --- | --- |
| The three R2 images render from the script | PASS |
| The seven R1 images | PASS. A full render gives the same pixels as the approved files, which were not replaced. |
| Counts in the drawings | PASS. The script calculates 5 tested, 1 removed and 41 queries (36 runs and 5 row checks). |
| High contrast, keyboard or screen reader | NOT_RUN |
| SSMS or SQL Server | NOT_RUN. Nothing here is a working screen. |

Before the first Git commit, the script was changed to clear Blender's last used folder, which had stored a Windows user name in the scene file. The images did not change. The inventory has the new hashes of the script and the scene.

## Assumptions to confirm

- **Row checks:** The drawings run one extra read-only query per case, to find out whether the test data contains it. They run after the user selects Run. U33 must confirm this design.
- **Column details:** Suggesting `NULL` amount needs the column definition from the test database before Run.
- **Placeholders:** The speed target, the pair count and the run limits are still not decided.
