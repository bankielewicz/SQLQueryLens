# Decision record: MVP scope, roadmap and mockups

This record covers planning and design only. No product code changed. Nothing was installed in SSMS or run against SQL Server.

| Field | Recorded value |
| --- | --- |
| Time and role | 2026-12-21 22:18 UTC. Claude Code, planning and design, at the project owner's request. |
| Trace | Whole Phase 1 backlog, E01 to E08. PRD pp. 1–5, 7, 10, 13, 15, 16, 19, 21, 22, 25, 26, 28–30. No task or requirement is completed by this record. |
| Baseline | Not a Git repository. Before editing, all 12 files in the [12 December inventory](2026-12-12-F01.1-F03.1.sha256) matched, and the planning CSVs were byte-identical to `docs/03-phase-1`. |
| Result | [71-file SHA-256 inventory](2026-12-21-mvp-rescope.sha256). Its own SHA-256 is `f6956de301efce998fa9ee37e7978c3f31c65addbf699759850e60a71f6b7739`. |
| Environment | Windows 11 build 26300, Python 3.15.2, .NET SDK 10.0.405 and 11.0.101, Blender 5.3.1 in a separate background process. |
| Review | Self-review, plus a second AI model's review of the session. No independent review of the final files. No product, security or release approval beyond the decisions below. |

## Decisions

The project owner made these decisions on 21 December 2026.

| Decision | Effect |
| --- | --- |
| Build a dockable SSMS extension although Microsoft does not support them. | Vendor support no longer blocks F01.2. The project must qualify each exact SSMS build and tell users about the limit. |
| Release a reduced, offline MVP first. | R1 explains a problem from selected SQL and a supplied plan. It opens no connection. |
| Lead with proving that a rewrite is both correct and faster. | Benchmarking becomes R2, the first release after the MVP. |
| Share one host shell with the Studio project. | F01.2 builds a shell without product rules. Its location and packaging are still open. |

These are review recommendations. The plan uses them as defaults until someone changes them.

| Default | Reason | Change it by |
| --- | --- | --- |
| Self-contained .NET 10 worker shipped in the same VSIX. | SSMS 22 hosts .NET Framework 4.8 and Core targets .NET 10. Users need no extra runtime. | F03.2 |
| Result batches under one shared header. | A 5,000-node plan at eight metrics per node would otherwise need roughly 24 to 42 MB of separate messages. | F03.2 |
| Accept pasted plan XML. | It avoids saving a file first and needs no host integration. | U03.1 |
| Add SQL Server 2025 to the P1 targets. | It is a current release. Version 1.0 listed 2019 and 2022. | F02.1 |

The PRD also contains new proposals that nobody has approved yet:

- The four benchmark verdicts on p. 15, and the target of zero wrong passes on p. 3.
- The rule that keeps SqlClient and SMO out of the host package on p. 4.
- The QA-10 and QA-11 scenarios on p. 28, and three added or reworded risks on p. 29.

## Release plan

| Release | Cards | Person-days | Sprints | Decision card |
| --- | --- | --- | --- | --- |
| R1 Offline MVP | 13 | 74 | 1–6 | [F11](../../backlog/items/F11.md) |
| R2 Verified rewrites | 9 | 51 | 2–7 | [F12](../../backlog/items/F12.md) |
| R3 Live evidence and pilot | 29 | 153.5 | 6–12 | [F10](../../backlog/items/F10.md) |
| Total | 51 | 278.5 | 12 | |

- Version 1.0 had 48 cards, 269 person-days and eight sprints, and the PRD estimated 14–18 weeks. The new plan takes 12 two-week sprints, or 24 weeks, because R1 and R2 are qualified before most R3 work starts.
- The MVP was first discussed as 11 cards and about 65 days. It is now 13 cards and 74 days. U13 keeps SSMS responsive (5.5 days) and F11 qualifies the MVP (3.5 days).
- The schedule assumes four engineers and a QA engineer. New and reworded tasks have not been re-estimated by the people who would do them.

R1 contains F01, F03, F04, F11, U02, U03, U05, U11, U13, U17, U19, U21 and U25. R2 contains F02, F12, U01, U06, U07, U24, U32, U33 and U37. R3 contains the rest.

## Backlog changes

Every version 1.0 ID is kept. There are three new cards.

- F11 qualifies the offline MVP using QA-10.
- F12 qualifies verified rewrites using QA-03 and QA-11.
- U39 checks findings against live metadata. It holds the part of DEV-02 that needs a connection.

| Dependency change | Reason |
| --- | --- |
| U11.1 and U13.1 no longer wait for U06.5. | Server cancellation is not needed offline. F03.2 and U02.2 cover local cancellation. |
| U19.1 no longer waits for U12.5. | R1 has no export. Redaction still comes before the exports in U26 and U34. |
| U21.1 now waits for U11.5 instead of U16.5. | Operator details come from the supplied plan, not a server. |
| U25.1 now waits for U21.5 instead of U16.5. | Same reason. |
| F06.1 now waits for F12.4. F09.1 and F09.3 now wait for U39.4. | Later qualification must include the new cards. |

These tasks have new wording: F01.1, F01.2, F01.3, F02.1, F03.2, U03.1, U04.4, U09.5, U11.3, U11.5 and U25.2. F01 and F02 also have new summaries. QA-01 moves from U11.5 to U09.5 in R3.

## Documents and mockups

- [PRD 1.1](../PRD.md) has the new positioning, host policy, shared shell, releases, acceptance tests, risks and decisions. Page markers and requirement IDs are unchanged. The PDF and Word files stay at 1.0 and now differ from it.
- The sales example now has a consistent cause. A Thursday deployment replaced a date range with `DATEDIFF`. The original measurements are kept. The split of the added time, about 900 seconds of Buffer I/O waits and 72 unattributed, is new and illustrative.
- The version 1.0 figures now state which phase they show.
- Three Blender mockups, drawn for R1 scope, show the [light pane](../figures/mvp-review-light.png), [dark pane](../figures/mvp-review-dark.png) and [six states](../figures/mvp-states.png). They use simulated data. The [script](../figures/source/mvp_mockups.py) regenerates them.
- [Host evidence](../host-evidence.md), the README, prompts, `AGENTS.md` and `CLAUDE.md` match the new plan. The only rule text changed in `AGENTS.md` is where the 1.0 baseline is kept.

## Checks

```sh
py -3 tools/check_plan.py
py -3 docs/05-plugin/skills/plan-task/scripts/plan.py --root . F03.2 --done F03.1
dotnet build tests/QueryAnalyzer.Core.Tests -c Release -warnaserror
dotnet run --project tests/QueryAnalyzer.Core.Tests -c Release --no-build
dotnet format whitespace src/QueryAnalyzer.Core/QueryAnalyzer.Core.csproj --verify-no-changes --no-restore
dotnet format whitespace tests/QueryAnalyzer.Core.Tests/QueryAnalyzer.Core.Tests.csproj --verify-no-changes --no-restore
blender --background --factory-startup --python docs/figures/source/mvp_mockups.py -- docs/figures
(cd docs && sha256sum -c SHA256SUMS.txt)
```

| Check | Result |
| --- | --- |
| Backlog consistency | PASS. 35 requirements, 51 cards, 250 tasks. Five deliberately broken copies were rejected. |
| Requirement text in the PRD, coverage CSV and cards | PASS. All 35 match. |
| Plugin planner with no ID, F01.2, F03.2, F11, F12 and U39 | PASS. It reads the new CSVs and still shows F01.2 blocked by F01.1. |
| Contract build with warnings as errors, then tests | PASS. No warnings, 47 passed and 0 failed on each SDK. The project folder has no `global.json` and uses 11.0.101. SDK 10.0.405 ran on a scratch copy. |
| Whitespace format check on both projects | PASS |
| Local links and heading anchors in maintained documents | PASS |
| Mockup text contrast, 19 color pairs per theme | PASS. All at least 4.5:1 by calculation. |
| `docs/SHA256SUMS.txt` | 13 of 14 match. `03-phase-1/SSMS-P1-Backlog-CSVs.zip` was already missing. |
| 12 December file inventory | 9 of 12 match. `AGENTS.md`, `README.md` and `docs/host-evidence.md` changed on purpose. The old inventory was not regenerated. |

**NOT_RUN:** any SSMS, VSIX, worker, SQL Server or accessibility test. The mockups are drawings, not evidence that SSMS can display them.

The link check, contrast calculation, requirement comparison, broken-copy tests and the script that regenerated the backlog were temporary. They are not in the repository and cannot be rerun from it.

## Open items

1. F01.1 needs a disposable Windows profile or VM with SSMS 22.13.0. Installing there needs approval.
2. F01.2 must settle where the shared shell lives and whether the products ship in one VSIX or two. The Studio project's documents do not yet mention this decision.
3. Signing and distribution must be settled before F01.5.
4. Before U37, set how much faster a rewrite must be and how many completed pairs are enough.
5. The Codex plugin's acceptance matrix still describes version 1.0. It does not know U39, F11, F12, QA-10 or QA-11, so use the cards and PRD for those.

**Next task:** F03.2, for the analysis engine role. Its only prerequisite, F03.1, has recorded evidence, and it does not need SSMS.

Changes were compared with a copy taken before editing. The inventory lists every changed or added file except this record and the inventory itself. Nothing was committed, pushed or published.
