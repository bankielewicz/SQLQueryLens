# Design record: improved MVP mockups

This record covers drawings and their captions. It completes no backlog task.

| Field | Recorded value |
| --- | --- |
| Time and role | 2026-12-21 23:24 UTC. Claude Code, design, at the project owner's request. |
| Baseline | The three mockups in the [21 December decision record](2026-12-21-mvp-rescope.md) |
| Result | [SHA-256 inventory](2026-12-21-mvp-mockups.sha256) |
| Environment | Blender 5.3.1 in a separate background process |
| Reviewer | Self-review of every image. No human or accessibility review. |

## What changed

| Image | Change | Source |
| --- | --- | --- |
| [Light](../figures/mvp-review-light.png) and [dark](../figures/mvp-review-dark.png) review | Adds search and zoom, operator icons, arrows that widen with row counts, a bar comparing rows returned with rows read, underlined evidence and the risk of the next test | PLN-01, PLN-02, PLN-03, ADV-01 |
| [High contrast](../figures/mvp-review-contrast.png) | New | F11.2, PRD p. 5 |
| [Findings page](../figures/mvp-findings.png) | New. Three findings with high, medium and low confidence | ADV-01, DEV-02 |
| [Narrow pane](../figures/mvp-narrow.png) | New. Docked beside the editor, with a list instead of the graph | PRD p. 5, compact mode |
| [States](../figures/mvp-states.png) | Adds the statement picker and canceled state | PRD p. 5, U03.2 |
| [Error states](../figures/mvp-errors.png) | New. Stale, too large, unreadable, time limit, version mismatch and stopped worker | SEC-03, F03 |

Every image is labeled as a draft with simulated data. Everything shown is in the R1 plan.

## Checks

| Check | Result |
| --- | --- |
| All seven images render from the [script](../figures/source/mvp_mockups.py) | PASS, about 10 seconds |
| Text contrast, 37 color pairs in each of three themes | PASS. The lowest is 4.56:1, against a minimum of 4.5:1. This is calculated, not tested with users. |
| Keyboard, screen reader, scaling or SSMS theme test | NOT_RUN. These need the real pane in F11.2. |

## Open items

- Rule IDs such as PRED-01, the 30-second limit and the confidence levels are placeholders. U25 names the rules.
- There is no mockup of R2, which verifies a rewrite.

The next development task is F03.3. See the [F03.2 record](2026-12-21-F03.2.md).
