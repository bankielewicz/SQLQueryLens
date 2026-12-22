# Phase 1 work cards

Plan 1.1, 21 December 2026, revised 22 December. 39 user stories and 12 engineering enablers. These are planned tasks. Check the current implementation and test results before assuming any predecessor is complete. Estimates are person-days for the proposed team. See [the project guide](../README.md) and [what changed from 1.0](../docs/handoffs/2026-12-21-mvp-rescope.md).

| Release | What it proves | Cards | Person-days | Decision |
| --- | --- | --- | --- | --- |
| R1 Offline MVP | Selected SQL and a supplied plan explain a problem without a connection | 13 | 74 | [F11](items/F11.md), sprint 6 |
| R2 Verified rewrites | A rewrite is accepted only when it is correct and faster | 9 | 51 | [F12](items/F12.md), sprint 7 |
| R3 Live evidence and pilot | All 35 Phase 1 requirements hold in a signed pilot | 29 | 153.5 | [F10](items/F10.md), sprint 12 |

Each release needs its own decision. Work for a later release can use idle capacity, but it never delays the current one. Each card names its release.

## Sprint 1 — Prove the host and test environment

Dock the shared shell on an exact SSMS build and settle worker contracts, file limits and a reproducible build before feature UI.

**Demo**  Dock the shell, capture a synthetic selection, round-trip a batched observation, reject an unsafe file and uninstall.

**Exit**  Record the build matrix, connection state, upgrade and removal results. Worker isolation and file-limit checks pass.
- [F01 · Prove the SSMS host](items/F01.md) — Enabler
- [F03 · Define worker and evidence contracts](items/F03.md) — Enabler
- [F04 · Automate build and packaging](items/F04.md) — Enabler
- [U02 · Bound file and report handling](items/U02.md) — SEC-03

## Sprint 2 — Launch and parse without running SQL

Accept an exact selection, batch, plan file or pasted plan and map every statement. Start the isolated lab and connections that R2 needs.

**Demo**  Select statement two of three, paste plan XML, parse a malformed batch and reject a bad certificate on the lab.

**Exit**  No workload is sent on open. Source offsets survive selection. The lab restores twice and target isolation checks pass.
- [U03 · Launch from SQL or file](items/U03.md) — UX-01
- [U05 · Parse T-SQL with source spans](items/U05.md) — DEV-01
- [F02 · Build the SQL qualification lab](items/F02.md) — Enabler
- [U01 · Isolate connections](items/U01.md) — SEC-01

## Sprint 3 — Read plans offline and stay responsive

Turn a saved or pasted plan into scoped evidence without a connection and keep typing unaffected.

**Demo**  Disconnect SSMS and read an actual plan. Show measured input delay, a canceled request and an audit entry without SQL text.

**Exit**  Missing counters never display as zero. Added p95 input delay stays below 100 ms and stale results never replace current ones.
- [U11 · Open saved Showplan files](items/U11.md) — PLN-01
- [U13 · Keep the editor responsive](items/U13.md) — NFR-01
- [U06 · Stop work without freezing SSMS](items/U06.md) — NFR-05
- [U07 · Audit without collecting SQL](items/U07.md) — SEC-05

## Sprint 4 — Navigate plans and explain findings

Give users a plan tree, graph and evidence-backed finding. Put a fail-closed gate in front of any test run.

**Demo**  Locate an index, collapse a branch, open the evidence for a finding and show a refused write.

**Exit**  The same operator stays selected across views. Every citation opens. Unknown targets and unsupported SQL cannot run.
- [U17 · Navigate plan graph and tree](items/U17.md) — PLN-02
- [U19 · Explain a finding](items/U19.md) — ADV-01
- [U24 · Gate benchmark execution](items/U24.md) — TST-01

## Sprint 5 — Inspect evidence and flag predicates

Finish the MVP analysis with operator details and predicate rules that use only the script and supplied plan.

**Demo**  Trace the DATEDIFF predicate to its scan and show 2.4 million rows read beside 8,100 returned. Alternate a paired lab run.

**Exit**  Source spans and evidence links are exact. Confidence drops when a type is unknown. Trial order and context are recorded.
- [U21 · Inspect operator evidence](items/U21.md) — PLN-03
- [U25 · Flag predicate and type issues](items/U25.md) — DEV-02
- [U32 · Alternate paired test runs](items/U32.md) — TST-02

## Sprint 6 — Qualify the offline MVP

Decide whether to release R1. Complete result equivalence for R2 and start permission-aware access for R3.

**Demo**  Complete the DailySales review offline with the keyboard, then show an equal-looking result that fails on duplicate counts.

**Exit**  QA-10 passes on the qualified build and a release or hold decision is recorded. QA-03 comparison cases pass.
- [F11 · Qualify the offline MVP](items/F11.md) — Enabler
- [U33 · Require equivalent results](items/U33.md) — TST-03
- [U04 · Expose data availability](items/U04.md) — UX-03

## Sprint 7 — Release verified rewrites

Prove that a rewrite passes only when it is correct and faster. Begin the wider launch, role and redaction work.

**Demo**  Compare the DailySales versions, show matching results and paired timings, then reject a faster wrong rewrite.

**Exit**  QA-03 and QA-11 pass. Incomplete runs stay inconclusive and an R2 release or hold decision is recorded.
- [U37 · Report performance and failures](items/U37.md) — TST-04
- [F12 · Qualify verified rewrites](items/F12.md) — Enabler
- [U08 · Switch role presets](items/U08.md) — UX-02
- [U09 · Launch from database objects](items/U09.md) — UX-01
- [U12 · Redact shared evidence](items/U12.md) — SEC-02
- [U31 · Trace rows through a plan](items/U31.md) — BIS-01
- [U39 · Check findings against live metadata](items/U39.md) — DEV-02

## Sprint 8 — Connect live and historical evidence

Add live requests, Query Store reads, plans on demand and protected cases to the same investigation.

**Demo**  Inspect a waiting grant, show 19 ms for the weighted example, retrieve one plan and refuse a second user.

**Exit**  Plan XML is fetched only on request. Source gaps are explicit and the protected store rejects another user.
- [U10 · See live work and grants](items/U10.md) — DBA-01
- [U14 · Protect saved cases](items/U14.md) — SEC-04
- [F05 · Implement Query Store reads](items/F05.md) — Enabler
- [U16 · Retrieve plans on demand](items/U16.md) — PLN-01
- [U18 · Break down procedures](items/U18.md) — DEV-04
- [U30 · Compare operator overlays](items/U30.md) — PLN-04

## Sprint 9 — Account for cache and reopen cases

Reconcile cache memory, reopen saved evidence and review incremental filters, query shape and large plans.

**Demo**  Reconcile a procedure allocation, reopen a case offline and open a 5,000-node plan.

**Exit**  Cache bytes count once per entry. Reopened values match. Over-limit plans exit with a clear reason.
- [U15 · Account for cache memory](items/U15.md) — CAC-01
- [U26 · Reopen a local investigation](items/U26.md) — UX-06
- [U28 · Review incremental predicates](items/U28.md) — BIS-03
- [U29 · Review query shape in context](items/U29.md) — DEV-03
- [U36 · Handle large plans safely](items/U36.md) — NFR-04

## Sprint 10 — Rank and browse within a collection budget

Add searchable cache and history grids while proving that collection stays cheap.

**Demo**  Open row 120, inspect its plan, return to the same filters and show the measured overhead.

**Exit**  QA-02 reconciles allocations and executions. Sampling meets its budget with no overlapping or bulk plan reads.
- [U20 · Rank cache reuse and cost](items/U20.md) — CAC-02
- [U22 · Browse and pin evidence](items/U22.md) — UX-04
- [U23 · Bound collection overhead](items/U23.md) — NFR-03

## Sprint 11 — Complete the feature set

Finish BI explanations, safe exports, accessibility and grid latency. Rehearse the pilot package.

**Demo**  Inspect join expansion, open both exported reports and repeat a complete review using only the keyboard.

**Exit**  QA-04 passes. All 39 stories have acceptance evidence and one immutable signed candidate exists.
- [U27 · Deliver the first useful grid](items/U27.md) — NFR-02
- [U34 · Export a redacted handoff](items/U34.md) — UX-06
- [U35 · Explain transformation cost](items/U35.md) — BIS-02
- [U38 · Complete an accessible review](items/U38.md) — UX-05
- [F06 · Rehearse the pilot package](items/F06.md) — Enabler

## Sprint 12 — Qualify and decide on the pilot

Recheck the complete candidate in three parallel tracks before a release or hold decision.

**Demo**  Review safety, performance and task completion together. Walk the evidence index and demonstrate rollback and hold.

**Exit**  Complete F07, F08 and F09 before F10. Record the decision with its evidence and owner.
- [F07 · Qualify privacy and execution controls](items/F07.md) — Enabler
- [F08 · Qualify SQL accuracy and performance](items/F08.md) — Enabler
- [F09 · Conduct role-based pilot reviews](items/F09.md) — Enabler
- [F10 · Decide and publish the pilot](items/F10.md) — Enabler
