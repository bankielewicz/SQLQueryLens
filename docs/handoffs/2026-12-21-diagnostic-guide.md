# Research record: diagnostic guide

This record covers research only. It completes no backlog task and changes no requirement.

| Field | Recorded value |
| --- | --- |
| Date and role | 21 December 2026, local time. Claude Code, research and documentation. |
| Requested by | Project owner: find articles by recognized experts on diagnosing SQL Server problems, use a team of subagents, and document the findings. |
| Result | [Diagnostic guide](../diagnostics/README.md) and [SHA-256 inventory](2026-12-21-diagnostic-guide.sha256) |

## What was added

- [Diagnostic guide](../diagnostics/README.md): rules for every finding, where to start, and numbers on which sources disagree.
- [Plans and rewrites](../diagnostics/rewrite-checks.md), with a proposed list of edge cases for rewrites.
- [SQL Server symptoms](../diagnostics/sql-server.md), [availability groups and clusters](../diagnostics/availability.md), and [hosts and applications](../diagnostics/host-and-application.md).
- [Sources](../diagnostics/sources.md): each claim that passed review, with its limits.
- One pointer each in `CLAUDE.md` and `README.md`.

## How it was done

Seven research agents each covered one topic. Six claims from Pinal Dave's articles were added separately. A script looked for the quoted words on each saved page. Two other agents then read each claim beside its source.

Of 375 claims, the reviewers judged 311 supported and 60 partly supported. We corrected those 60 and reworded some of the others for clarity. Four were left out because their pages could not be opened.

## Checks

| Check | Result |
| --- | --- |
| Quotes found on the cited pages | PASS for every claim used. Five needed reading by eye, because of punctuation or line breaks. |
| Claims reviewed against their source | PASS. Every claim cited in the guide was supported or corrected. |
| Finished text compared with the claims | PASS after corrections. The two reviewers found 57 problems, then checked the fixes and found 9 smaller ones. One of those 9 was rejected, because the page supports the text. The last 8 fixes were not read again. |
| Edge-case examples worked out by hand | PASS for 25 examples, after column types were added to several. |
| Edge-case examples run in SQL Server | NOT_RUN. No isolated target exists yet (F02). |
| Links in maintained documents | PASS. All 1,062 local links work. |
| `py -3 tools/check_plan.py` | PASS. Plan consistency only. |
| Other project files unchanged | PASS. Compared by hash with the state before this work. Only the files listed above are new or changed. |
| Build and tests | NOT_RUN. No code changed. |

## Limits

- Claude agents did the research and the review. No person has checked it. A DBA should do so before any of it becomes a product rule.
- Pages were read on 21 December 2026 and can change. No copies are kept in the project.
- Three Broadcom articles need a sign-in, and the `sp_WhoIsActive` documentation has an expired certificate. Neither is used as evidence.

## Open items

1. Approve or change the proposed edge cases, and decide who chooses them for each query. This is due before U37 (PRD page 29).
2. Decide whether availability groups, virtual machine hosts and application servers join the scope. The PRD covers none of them today.
3. Accept the entry numbers (DG) as rule IDs, or choose another scheme, before U19 starts.
4. Run the edge-case examples on an isolated SQL Server once F02 provides one.
