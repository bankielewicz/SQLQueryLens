# SSMS Query Analyzer — PRD 1.1

Revised 21 December 2026. This file is the maintained specification. The PDF, Word and Excel files in `02-requirements` preserve version 1.0 and do not contain these changes. Page markers keep the 1.0 numbering so task cards can cite them. Requirement IDs are unchanged. See [what changed and who decided it](handoffs/2026-12-21-mvp-rescope.md).

PRODUCT REQUIREMENTS DOCUMENT

## Query Analyzer

for SQL Server Management Studio

Query performance, execution plans and plan cache analysis for DBAs, BI developers and T-SQL developers.

> DESIGN SCENARIO     /     SALES REPORTING<br>Why did the morning refresh finish late?<br>A DBA isolates extra CPU time. A BI developer traces the delay to one extract. A T-SQL developer checks the access path and tests a change. Each person can inspect the same evidence.

| Document control | Planning baseline |
| --- | --- |
| Version and status | 1.1   /   Host build, MVP scope, product lead and shared shell approved. Other scope is proposed |
| Prepared | 11 December 2026, revised 22 December 2026 |
| Audience | Product, UX, SQL engineering, platform, security and QA |
| Delivery model | Four phases. Phase 1 ships as an offline MVP, then verified rewrites, then live evidence and a pilot |

Query Analyzer is a working name. Screens and example measurements are illustrative. Estimates, targets and platform choices require validation before commitment.

02    /    GUIDE

## How to use this specification

Start with the decisions below. Then choose a role or follow the full path from the SSMS workspace to release acceptance.

| Page | Section | What it covers |
| --- | --- | --- |
| 03 | Product outcomes | Goals, measures and scope boundaries |
| 04 | Compatibility | Host feasibility, support tiers and packaging |
| 05 | Interaction design | Navigation, safety states and shared commands |
| 07 | DBA workspace | Workload triage, regressions and plan cache |
| 10 | BI developer workspace | Refreshes, generated SQL and warehouse loads |
| 13 | T-SQL workspace | Editor analysis, rewrites and benchmarking |
| 16 | Shared analysis | Plans, recommendations, monitoring and AI |
| 19 | Technical architecture | Components, permissions, data and calculations |
| 23 | Quality requirements | Security, privacy, performance and resilience |
| 25 | Development plan | Estimates, gates, dependencies and rollout |
| 28 | Release verification | Test cases, risks and open decisions |
| 30 | Engineering references | Microsoft documentation and terminology |

### Decisions for the first planning review

Product   Decided on 21 December 2026. Lead with verified rewrites and release an offline MVP first. The first demonstration is the T-SQL path on page 13 with a supplied plan. The full sales refresh on pages 7 and 10 needs P2 and P3 features.

Engineering   Decided on 21 December 2026. Build a dockable SSMS extension and qualify each exact build ourselves. Validate native tabs, host session access and other optional surfaces before relying on them.

Governance   Confirm who can collect telemetry, where benchmarks may run and which fields may leave a workstation.

> Reading the requirements<br>Each ID has a target phase, required behavior and acceptance test. P1 is delivered in three releases, R1 to R3. R1 is the minimum viable release. Later requirements become mandatory at their own gate. The version 1.0 workbook mirrors these IDs.

03    /    PRODUCT DEFINITION

## Outcomes and boundaries

The extension helps a team choose which SQL problem to work on, explain the evidence and verify a change without losing the original context.

### What makes this different

Lead with proof. A rewrite is accepted only when it returns the same results and runs faster under recorded conditions. Plan viewing and rule checks are already well served. SSMS has a plan viewer, and [Performance Studio](https://github.com/erikdarlingdata/PerformanceStudio) is free, open source and rule-based. Its readme, checked 21 December 2026, describes side-by-side plan comparison. We found no mention of checking that two versions return equal results.

R1 therefore stays small. It finds and explains a problem inside SSMS without connecting. R2 follows immediately with the verified rewrite.

### Users and jobs to be done

| User | Starting question | Decision the tool supports |
| --- | --- | --- |
| Database administrator | Which changes explain this load or incident? | Prioritize a query, wait or blocker and prepare a reversible response where possible. |
| BI developer | Why did a refresh miss its deadline? | Identify the critical step, distinguish source cost from other delay and validate totals. |
| T-SQL developer | Which expression or plan choice is expensive? | Test a rewrite against representative inputs and accept it only when correct. |

### Proposed product measures

Use matched tasks with and without the extension, alternate the order and record completion, accuracy and time. Participation is opt-in. Report counts and uncertainty with the results.

| Measure | Initial target | How to evaluate |
| --- | --- | --- |
| Triage time | 30% lower median | Time from opening a case to choosing the correct next investigation. Compare each role separately. |
| Independent completion | At least 8 of 10 per role | Ten participants per role attempt a seeded incident without facilitator help by the relevant release gate. |
| Finding quality | ≥90% precision | Expert review of at least 50 high-impact findings over the supported fixture set. Publish missed cases too. |
| Safety | Zero violations | No silent workload execution, unauthorized collection or seeded secret in a default export. |
| Verified rewrites | Zero wrong passes | Seed rewrites that change rows, types, NULLs or duplicate counts. None may be reported as correct. |

### Scope limits

The core analyzes SQL Server queries, plans and the execution plan cache. It can surface buffer pool pressure as context. It does not manage data pages, replace backups or provide a full infrastructure monitoring service.

R1 opens no SQL connection. It has no query execution, export or saved cases.

After P1, the product will also use evidence about availability groups, virtual machine hosts and application servers. It starts with files that an administrator supplies. It reads those files and does not connect to or monitor those systems.

The extension will not automatically tune production, infer client behavior from server aggregates, or certify that arbitrary SQL is safe. AI, unattended monitoring and external connectors are optional.

04    /    PRODUCT DEFINITION

## Host and platform support

Target one verified Windows SSMS build family first. Publish the exact compatibility matrix with each signed package. Microsoft [does not support third-party extensions](https://learn.microsoft.com/en-us/ssms/faq#are-extensions-supported-in-ssms) and does not actively block them. This project owns qualification and support for its package and tells users so.

| Surface | Proposed scope | Qualification and fallback |
| --- | --- | --- |
| SSMS host | P1 candidate is SSMS 22 on a vendor-supported Windows configuration. | Validate extension registration, docking, editor selection, upgrade and unload on a clean host for each exact build. A failed host gate blocks the SSMS release. |
| SQL Server | P1 targets SQL Server 2019, 2022 and 2025. Start with representative supported builds. R1 needs no server. | Test capability and database compatibility level separately. Qualify newer engine versions before listing support. |
| Azure SQL | P3 targets Azure SQL Database and Managed Instance as separate adapters. | Probe each platform. Database-level visibility must never be labeled as a complete server view. |
| Offline work | P1 accepts local .sql and .sqlplan files and pasted plan XML. Redacted investigation packages are portable. | No server connection required. Disable live metrics, refresh and execution until a target is selected. |
| Optional services | P3 collector and team store. P4 policy-controlled AI and CI adapters. | A service outage leaves local analysis usable. No managed database requires extension-owned objects. |

### Integration feasibility gate

Required for R1   Load, open and close a dockable tool window. Read explicitly selected text or accept pasted SQL. Open a plan file or pasted plan XML. Run without blocking normal query editing.

Required from R2   Connect with a user-approved identity.

Conditional   Use editor adornments, Object Explorer commands, native result tabs and live connection context only when a documented interface works on the qualified build. Otherwise expose the same action in the tool window with explicit target confirmation.

Packaging   Use the standard VSIX installer with an explicit SSMS version range, and sign releases. Verify extension trust, enterprise deployment, upgrade and clean removal. Never patch the SSMS installation or extract host credentials.

Isolation   Keep SqlClient, SMO and other SSMS libraries out of the host package. Microsoft [linked SSMS 22.3 extension failures](https://techcommunity.microsoft.com/t5/sql-server-blog/announcing-database-instructions-and-a-lot-of-fixes-in-sql/ba-p/4494468) to updated versions of those two libraries. The worker carries its own dependencies. Repeat the smoke test for every SSMS update before widening the supported range.

### Shared host shell

Query Analyzer and the separate Studio project use one host shell. It owns docking, commands, selection capture and worker lifecycle. Each product keeps its own rules, views and release decision. Start from the [22.11.3 feasibility probe](host-evidence.md#recorded-host-experience). Decide in F01.2 where the shell code lives and whether the products ship in one VSIX or two.

> Decision boundary<br>Approved 21 December 2026. Build the dockable extension without vendor support. If docking fails on the qualified build, return for a product decision on host version or a companion app. A standalone viewer cannot satisfy the SSMS release gate.

05    /    USER INTERFACE

## The investigation workspace

An investigation pins the target, SQL statement, time range and supporting evidence. Role presets change the opening view and preferred metrics while preserving that scope.

### Navigation and actions

| Surface | Interaction | Design contract |
| --- | --- | --- |
| Start | Analyze Selection, Open Plan or Paste Plan XML. Analyze Object and Investigate Server arrive in R3 | Detect statement boundaries. If selection spans multiple statements, show a picker or analyze the batch. No execution on open. |
| Context strip | Target, database, identity, capture time, time zone, window, role and access mode | Show it on every page. Without a connection, name the script, plan source, plan kind and capture time, and say “Offline”. Keep the active target visible. On editor connection change, prompt to start a new investigation or retain the pinned target. |
| Primary pages | R1 has Query plan and Findings. R2 adds Verify. R3 adds Workload and Plan cache. P3 adds Refresh | Hide pages that a release does not contain. Open the selected row in context. Provide Live, History, Compare and Validate as secondary views. Preserve sort, filters and scroll position on Back. |
| Finding details | Evidence, possible cause, risk, next test and references | Link SQL span, operator and time bucket. Label uncertain links. Expand properties or copy a sanitized summary. |
| Actions | Pin baseline, compare, preview script, benchmark or export | Name the target on every execution dialog. Show the operation, required access, test limits and cancellation controls. |
| Compact mode | Dock below editor or move to another monitor | Collapse the inspector to a labeled tab. Keep target and stop controls visible. Provide a list alternative to the plan graph. |

### Accessibility and feedback

Use host theme tokens, high-contrast icons with text and standard keyboard commands. Preserve logical focus order between editor, grid, plan and findings. A screen reader must announce selection, units, warnings and progress without reading every refresh.

> States to design<br>Loading shows elapsed time and Cancel. Empty results identify the filter and covered period. Access denied identifies the missing capability. Stale results show capture time and Retry. A partial comparison identifies excluded data.

### MVP screens

These drafts show R1 at realistic docked sizes. They use simulated data and are not captures of a working extension. Rule IDs such as PRED-01 are placeholders until U25 names the rules.

![MVP review pane in the light theme](figures/mvp-review-light.png)

Figure 5. R1 review pane. The finding points to the predicate on line 16. The plan supplies the row counts. Search, zoom and Fit act on the operator list and graph together (PLN-02). Wider arrows carry more rows, and each arrow also shows its number. Underlined evidence opens the measurement (ADV-01). The strip shows the source, plan kind, capture time and offline state. The next test is standard text from the rule (ADV-01) with the column name filled in. It is not a generated diff (DEV-06, P2). “Go to line 16” uses the parser’s source line (DEV-01), not plan-to-source linking (DEV-05, P2).

![MVP review pane in the dark theme](figures/mvp-review-dark.png)

Figure 6. The same pane in a dark theme. Colors come from host theme tokens, and every status also has text.

![MVP states](figures/mvp-states.png)

Figure 7. Start, statement picker, loading, canceled, estimate-only and no-finding states. No state shows a missing counter as zero.

![MVP error states](figures/mvp-errors.png)

Figure 8. States that need a user decision. An edit marks results stale. A plan that is too large or incomplete is not opened (SEC-03). A time limit, a version mismatch or a stopped worker each gives a readable reason and a next step. They follow the [worker protocol](worker-protocol.md).

![MVP Findings page](figures/mvp-findings.png)

Figure 9. Findings page for a script with three statements, sorted by rows read (ADV-01). Missing evidence lowers confidence. The plan does not state the declared type of a column, so the conversion finding stays at medium until U39 can check it with a connection.

![MVP pane docked beside the editor](figures/mvp-narrow.png)

Figure 10. Compact mode, docked beside the editor. The operator list replaces the graph, and the inspector becomes a labeled tab.

![MVP review pane in high contrast](figures/mvp-review-contrast.png)

Figure 11. High-contrast theme. Tags and cards gain borders, because fill colors carry no meaning here. F11.2 checks the real pane.

06    /    SHARED REQUIREMENTS

## Workspace behavior

These commands establish a common investigation before any role-specific analysis. All roles can access them subject to actual permissions.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| UX-01<br>P1 | Context-aware launch<br>Offer commands for selected SQL, batch, module, database, instance and saved plan. Preserve document version and offsets. | Select statement two in a three-statement batch. Only its text is analyzed. No submitted workload appears on the server. |
| UX-02<br>P1 | Role presets<br>Remember the last role per profile. Keep the selected query, plan and baseline when switching roles. | Switch from DBA to BI on the same query. Scope stays fixed and a denied capability stays denied. |
| UX-03<br>P1 | Connected and offline use<br>Probe each source independently. Explain access gaps, missing capture and stale data. Allow local plan review. | Deny Query Store access, then disconnect. Cached evidence keeps its timestamp and a new local file still opens. |
| UX-04<br>P1 | Investigation navigation<br>Search, sort and page Query Store or cache rows by database, time, query, plan, known application and resource. Pin a comparison. | Drill into row 120 and return. Ordering, filters, selected row and time range are restored. |
| UX-05<br>P1 | Accessible interaction<br>Support keyboard navigation, high contrast, screen-reader labels and a hierarchical operator list. | At 200% display scaling, complete a plan review without a mouse. No action relies on color alone. |
| UX-06<br>P1 | Portable handoff<br>Save a local case. Export a redacted HTML report and CSV metrics with source scope, findings, decisions and next tests. | Reopen offline and compare the same metric values. A recipient sees source gaps and no seeded literals or credentials. |

> Minimum shared context<br>Every view shows scope, capture time, units and evidence source. A newly selected SSMS connection never silently redirects an existing investigation.

07    /    DBA EXPERIENCE

## Find the change driving load

A DBA starts with workload impact, separates demand from per-call cost and checks whether a plan change or a resource bottleneck warrants action.

![dba](figures/dba.png)

Figure 1. Version 1.0 concept for P2 (DBA-04 and PLN-05). The two complete Query Store windows use the same database, procedure and local hour. The statement text changed between them. The pane must also show the context strip from page 5. Values are illustrative.

### Investigation sequence

1   Rank impact.   Sort by additional total CPU in comparable windows. Open dbo.DailySales and see that both periods contain 180 calls. CPU per call rose from 120 ms to 720 ms.

2   Inspect evidence.   A Thursday deployment replaced a date range with DATEDIFF, so an index seek became a scan. The two texts have different Query Store IDs. Link them through the procedure, label the link inferred and compare them only on that basis. Extra CPU explains 108 of the 1,080 added seconds. Buffer I/O waits cover about 900. Show the remaining 72 seconds as unattributed. Check for blocking separately.

3   Decide.   Save the baseline and the competing explanations. Open the correlated refresh if a reliable link exists. Preview a scoped intervention only after reviewing its risks.

> Acceptance walkthrough<br>With Query Store unavailable, allow live and cached investigation. Disable historical regression claims and identify the missing time coverage. The same case must remain usable after reconnecting.

08    /    DBA REQUIREMENTS

## Workload and incident diagnosis

Live evidence answers what is happening now. Historical evidence explains which workload changed. The interface must show which source supports each conclusion.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| DBA-01<br>P1 | Live requests and pressure<br>Show sessions, active requests, CPU, reads, writes, duration, waits, DOP, parallel workers and grant queues where exposed. | A queued request shows requested memory and wait time. A running query shows granted memory separately. |
| DBA-02<br>P2 | Blocking and transactions<br>Build a blocking tree including idle holders, transaction age and available last SQL. Mark incomplete or non-session blockers. | A sleeping transaction blocks two sessions. Display one root, both victims and the last batch labeled historical. |
| DBA-03<br>P2 | Resource drill-down<br>Show interval waits, file latency, physical I/O, memory pressure, worker use, TempDB space and contention with scope. | A wait reset breaks the trend. File latency uses the same interval’s I/O count. No I/O displays as unavailable latency. |
| DBA-04<br>P2 | Regressions and plan share<br>Compare matched periods, split volume and cost, and show successful, failed and aborted executions, wait categories and plan share. | For 100 calls at 10 ms and 200 at 15 ms, attribute 1 s extra CPU to volume and 1 s to per-call cost. |
| DBA-05<br>P2 | Deadlock review<br>Read authorized Extended Events records or saved graphs. Show resources, owners, waiters, statements and victim. | A two-session cycle highlights the victim. Expired events produce a coverage warning, never a claim of no deadlocks. |
| DBA-06<br>P2 | Query Store health<br>Report actual versus desired state, capture policy, space, retention, gaps, force status and failure details where available. | A read-only store retains historical browsing. A failed force shows its reason and last attempt if available. |

> Live collection policy<br>Refresh is manual on first use. Opt-in sampling is scoped to the visible target. Server-wide pressure and database-only metrics must be labeled separately.

09    /    DBA REQUIREMENTS

## Plan cache and remediation

Expose which plans occupy memory, why distinct contexts exist and how much evidence supports an intervention.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| CAC-01<br>P1 | Cache inventory<br>Show entries and bytes by cache type, object type and known database. Separate procedures, prepared plans, ad hoc plans and stubs. | A procedure with five statements contributes its bytes once. Unattributed entries remain in the total. |
| CAC-02<br>P1 | Reuse and memory<br>Rank by size, age, lookups, observed executions and single-use ad hoc footprint. Show statement cost beside the parent plan. | Show lookup count separately from execution count. Entries without statement counters still appear. |
| CAC-03<br>P2 | Duplicate candidates<br>Group literal variations and similar query shapes. Compare database, parameter types, SET options and cache-key attributes. | Two SET contexts and a parameter-sensitive dispatcher with variants remain distinct. A matching hash alone proves no waste. |
| CAC-04<br>P2 | Churn and compiles<br>Compare snapshots and expose new, missing and recompiled entries. Use counters or events for compilation rates when available. | Restart, reset or a generation change starts a new series. A missing entry says “no longer observed” without independent eviction evidence. |
| CAC-05<br>P2 | Scoped intervention<br>Preview plan force or unforce, supported hints, targeted eviction, statistics, parameterization and configuration scripts. Never auto-apply. | A force preview names database, query and plan, existing state, required rights, validation and reversal. A stale target blocks the proposal. |
| CAC-06<br>P2 | Post-change review<br>Save change time, reviewer, scope, risk, verification window and recovery steps. Mark irreversible effects explicitly. | After targeted eviction, explain that prior cache state cannot be restored. Offer a fresh comparison when coverage is sufficient. |

> Excluded actions<br>Never clear an instance-wide cache as a tuning shortcut or benchmark step. Occupied bytes are an observation. Any estimate of reclaimable memory must state its assumptions.

10    /    BI DEVELOPER EXPERIENCE

## Explain a missed refresh deadline

A BI developer starts with the business deadline, checks the critical sequence of steps and opens the source SQL behind the delay.

![bi](figures/bi.png)

Figure 2. Version 1.0 concept for P3 (BIR-01, BIR-02 and BIR-05). The example assumes an instrumented job log with run IDs. Each bar represents a sequential run. The deadline is expressed in the job’s local time.

### Investigation sequence

1   Establish the miss.   Both Monday runs start at 06:00. Setup and publishing total three minutes. SQL extraction grows from six to 24 minutes. The 06:27 finish misses the 06:20 deadline by seven minutes.

2   Trace the extract.   Expand 180 daily slices. Compare the same date windows, rows and reads per unit of work. Inspect the SQL behind one slow slice. Show any unmatched calls separately.

3   Validate delivery.   After a test change, rerun the pipeline on matching data. Reconcile row counts, distinct business keys and sales totals. Confirm the deadline and any downstream dependency.

> Correlation rule<br>A matching run identifier can support a verified link. A shared login and overlapping time range support only a candidate match. Keep unknown client or gateway time visible.

11    /    BI REQUIREMENTS

## Reporting and warehouse SQL

Make source-side analysis useful before installing a connector. Start from a saved statement, plan or view of query history.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| BIS-01<br>P1 | Data movement<br>Display rows read, operator output, intermediate rows, final rows and logical reads separately when captured. | A scan reads 2.4 million rows and outputs 8,100. The aggregate emits 100 rows. The three counts retain distinct labels. |
| BIS-02<br>P1 | Transformation cost<br>Identify late filters, unused projections, join expansion, repeated sorting, DISTINCT, aggregates and spill evidence. | A many-to-many join is flagged for review with input and output counts. No duplicate removal is recommended without a key check. |
| BIS-03<br>P1 | Incremental filters<br>Inspect lower and upper bounds, type conversions and partition predicates. Show actual partition access when available. | An estimated plan can suggest a boundary issue. Only captured execution evidence confirms which partitions were touched. |
| BIS-04<br>P2 | Columnstore performance<br>Surface rowgroup size, deleted rows, segment reads or skips when measured and row versus batch execution by operator. | A mixed-mode plan shows the correct mode per operator. Missing segment counters stay unknown. |
| BIS-05<br>P2 | Warehouse loads<br>Review batch throughput, staging indexes, load logging, TempDB use, statistics, skew and concurrency where measured. | A doubled load with doubled duration has unchanged rows per second. A shared log counter remains server or database scoped. |
| BIS-06<br>P2 | Data quality checks<br>Compare expected dates, counts, distinct keys, business sums and configurable tolerances against a supplied baseline. | A faster load with unchanged counts but an incorrect sales total fails verification. Missing checks show “unverified”. |

> Interpretation<br>A scan can be the right access method for an analytical query. Explain which partitions or rows could potentially be avoided and what evidence would confirm the improvement.

12    /    BI REQUIREMENTS

## Pipelines and external systems

Connect a job, report or semantic model to SQL only when the available identifiers and diagnostics support the relationship.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| BIR-01<br>P3 | Run inventory<br>Ingest SQL Agent and SSISDB history. Group runs, steps, attempts, schedules, owners, outcomes and deadlines by stable source IDs. | A failed step with a successful retry retains both attempts and produces a single final run outcome. |
| BIR-02<br>P3 | Critical path<br>Show overlapping steps, dependencies, retries, known blocking and unmatched time. Calculate elapsed time using run boundaries. | Two independent ten-minute steps starting together finish in ten minutes. No critical path is asserted without dependency data. |
| BIR-03<br>P3 | Power BI and Power Query<br>Support refresh history and permitted gateway or diagnostic imports. Separate Import and DirectQuery workloads and identify generated SQL. | A repeated visual call shows fan-out when traced. Without client diagnostics, folding, DAX and rendering time stay unknown. |
| BIR-04<br>P3 | Other pipeline sources<br>Provide adapters or documented imports for Azure Data Factory, SSRS, Analysis Services and custom ETL. Preserve IDs, time zones and source scope. | One sample per source round-trips with its run ID. Re-importing the same batch does not duplicate steps. |
| BIR-05<br>P3 | Refresh comparison<br>Compare equivalent models, partitions, slices and data volumes. Display throughput, reads per million rows and deadline slack. | One job with 180 slices maps to 180 correlated calls. Ambiguous statements are listed separately from verified totals. |
| BIR-06<br>P3 | Delivery alerts<br>Allow opt-in deadline, failure, volume and normalized throughput alerts with quiet hours, owner and recovery state. | A late retry triggers one incident. On recovery close that incident. A stale feed triggers a coverage warning instead. |

> Connector contract<br>Define read scopes and supported API or file formats per source. A connector may be disabled independently. SQL-only investigation remains available with no BI credentials.

13    /    T-SQL DEVELOPER EXPERIENCE

## From statement to tested change

A developer selects a statement, opens a captured execution plan and uses operator evidence to choose a rewrite worth testing. In the example, last Monday’s version used a half-open date range. A Thursday deployment replaced it with DATEDIFF. The function on OrderDate prevents an index seek, which is why this Monday reads every row.

![tsql](figures/tsql.png)

Figure 3. Version 1.0 concept, mostly P1. The scan’s estimate is close to its output. The large gap between rows read and rows returned suggests an access-path investigation. In R1 the parser supplies the line number for the predicate. General links between operators and source (DEV-05) and generated rewrites (DEV-06) remain P2. Figure 5 shows the R1 version.

### Investigation sequence

1   Locate the predicate (R1).   Open the finding for line 16. Inspect the residual expression, index key order, column type and parameter type. Check that both dates use the same calendar convention.

2   Plan the test (R1).   Show the range as the next test, not as a verified fix. For @Day of type date and OrderDate of type datetime2, test the half-open range shown above. Guard the maximum date before adding a day. Test midnight, fractional seconds and NULL behavior.

3   Verify (R2).   This is the headline demonstration. Alternate both versions on an approved copy of the data. Compare empty, common and high-volume days. Require identical stores and sums, then compare reads, CPU, variability and elapsed time. Figures 12 to 14 on page 15 show the screens.

> A finding is a hypothesis<br>One captured slice cannot prove a whole refresh will finish earlier. A rewrite must pass result checks and representative benchmarks before it can be recommended for release.

14    /    T-SQL REQUIREMENTS

## Editor and procedure analysis

Keep typing responsive. Surface a small number of defensible findings with a path to the expression, supporting evidence and a safe experiment.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| DEV-01<br>P1 | Language-aware analysis<br>Use a version-aware T-SQL parser. Support selection, batch, file and module analysis with line, column, severity and rule ID. | A batch containing comments, strings and GO separators maps findings to the correct source span. Syntax errors do not crash analysis. |
| DEV-02<br>P1 | Predicate and type rules<br>Flag expressions on filtered keys, implicit conversions, leading wildcards and type mismatches. Check metadata where visible. | A conversion on an indexed column points to the plan warning if present. Unresolved types lower confidence. |
| DEV-03<br>P1 | Query shape rules<br>Review SELECT *, DISTINCT, repeated subqueries, cursor loops, sorting, scalar UDFs, table variables and temporary objects in context. | A scalar UDF confirmed as inlined avoids a generic row-by-row warning. A scan alone does not trigger an error. |
| DEV-04<br>P1 | Procedure breakdown<br>Show statements and static branches. Connect statement costs where possible. Identify dynamic calls, nested modules and repeated work. | For a conditional procedure, distinguish estimated branches from observed activity. Unresolved dynamic text has no fabricated cost. |
| DEV-05<br>P2 | Source and plan linking<br>Navigate both ways between a SQL span and a plan operator. Mark ambiguous mappings after rewrites or source edits. | A stale selection offers remapping before navigation. A many-to-one mapping offers a choice of matching spans. |
| DEV-06<br>P2 | Rewrite review<br>Offer rule-based diffs with preconditions, type checks, concurrency implications and validation cases. Review transaction scope and error paths. | Open a candidate in a separate editor buffer. Reject an unsafe date boundary and leave the original text unchanged. |

> Noise controls<br>Allow per-rule severity, temporary suppression with reason and restore defaults. Describe the evidence needed to turn a code smell into a measured performance issue.

15    /    T-SQL REQUIREMENTS

## Controlled query benchmarking

A faster wrong result fails. A benchmark with inadequate coverage remains inconclusive. The extension must display the test context with every comparison. This page defines R2, the first release after the MVP.

| Verdict | When it applies |
| --- | --- |
| Correct and faster | Results match in every tested case, the required edge cases were tested and the chosen measure meets the recorded improvement threshold across enough completed pairs. |
| Correct, not faster | Results match and the required edge cases were tested, but the improvement does not meet the recorded threshold. |
| Wrong result | Any difference in columns, types, NULLs, values or duplicate counts. Timing is never presented as a win. |
| Inconclusive | Truncated or unsupported results, timeouts, too few completed pairs or a required edge case, such as rows at midnight, that was not tested. |

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| TST-01<br>P1 | Explicit test boundary<br>Require an approved isolated database, test credential, target review, time and row limits and deliberate Run. Refuse unknown targets and arbitrary batches. | A write, SELECT INTO, external access or unknown procedure is blocked in the initial runner. Opening a file issues no workload. |
| TST-02<br>P1 | Repeatable A/B runs<br>Record version, data snapshot, compatibility, session settings, parameters, isolation, cache state and order. Separate warm-ups and alternate A/B with B/A. | One warm-up and five measured runs per version produce ten timed results. No shared cache is cleared. |
| TST-03<br>P1 | Correctness gate<br>Compare column shape, types, NULLs, values and duplicate counts on bounded results. Compare order only with an explicit deterministic contract. | Two sets with identical distinct rows but different duplicate counts fail. Truncated or unsupported results cannot pass. Matching results without a required edge case are inconclusive. |
| TST-04<br>P1 | Performance report<br>Display per-run CPU, elapsed time, reads, writes and available grants or spills. Separate profiling runs. Report mean, median, spread and sample size. | A timeout is visible as a failed trial. With only five complete trials, suppress p95 and retain raw values. |
| TST-05<br>P2 | Parameter matrix<br>Test rare, typical and large cases. Show compiled versus runtime values when permitted and distinguish intentional plan variants. | A rare case that doubles in cost remains visible when the combined mean improves. No distribution is inferred from one value. |
| TST-06<br>P2 | Multiple candidates<br>Compare more than two versions, record per-case thresholds and save a sanitized test manifest with copyable review notes. | A candidate that wins on reads but breaches a configured latency limit fails the stated performance criterion. |

> Execution policy<br>Static parsing alone cannot guarantee safety. Enforce test-only credentials and environmental isolation. Refuse unapproved access paths. A transaction rollback cannot undo every possible side effect.

### Required edge cases

Query Analyzer compares both versions and suggests the edge cases whose pattern appears in either one. The user confirms the list and can add cases. Removing a case needs a reason, which is stored with the result. If the test data has no matching rows, the case counts as not tested and the verdict is Inconclusive.

The [starting list](diagnostics/rewrite-checks.md#starting-list-of-edge-cases) has 25 cases, approved on 22 December 2026. None has been run in SQL Server yet. A case becomes required only after its example has been run on the isolated lab and behaves as described.

### Verify screens

These drafts show R2. They use simulated data and are not captures of a working extension. The 20% speed target, the five required pairs and the run limits are placeholders. The three days follow the demonstration on page 13. The full parameter matrix stays in TST-05 (P2). Product and QA set the target and the pair count before U37 (page 29). The drawings assume one read-only row check per edge case, to find out whether the test data contains it. U33 must confirm that.

![Verify page with a correct and faster rewrite](figures/r2-verify-pass.png)

Figure 12. A rewrite that passes. The headline names the tested days, because a match on those days does not prove every date. Results are compared first, then speed (TST-03, TST-04). Each tested day has its own row. Every measured run for the selected day is listed beside the plot. The edge-case list shows the days that covered each case. It never says that a case matched, because a day's result cannot be split by case. Version B fails for 31 December 9999, so the user removed that case and gave a reason. Page 13 asks for the guard that the reason describes. The test ran with a warm cache, so its elapsed times are shorter than those of the morning refresh.

![Verify page with a wrong result](figures/r2-verify-wrong.png)

Figure 13. A rewrite that fails. BETWEEN includes midnight of the next day, so version B counts orders from the next day on two of the three days. Only those two days have orders at the next midnight. The common day alone would have matched, and Next midnight would then have been listed as not tested. No timing is shown, even for the day that matches. Result values stay in memory (SEC-04) and out of the audit record (SEC-05).

![Verify states](figures/r2-verify-states.png)

Figure 14. Setup, edge cases, run review, progress, unconfirmed stop, the other verdicts and two refusals. Query Analyzer suggests the edge cases and the user confirms them (panel 2). Removing one needs a reason (panel 3). If the test data does not contain a required case, the verdict is Inconclusive even when every result matches (panel 10). No test query runs until the user selects Run (TST-01). After Stop, the pane does not claim that the server has finished (NFR-05). Panel 8 uses a different query, because DailySales groups by store and cannot return duplicate rows.

16    /    SHARED ANALYSIS

## Execution plan explorer

A graphical view and a keyboard-accessible tree share the same selected operator. Display measured work and optimizer estimates in separate modes.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| PLN-01<br>P1 | Plan intake<br>Load Showplan XML from saved files, pasted text, permitted cached or Query Store plans and explicitly requested estimated plans. Identify actual runtime counters per node. | Open a multi-statement plan. An ordinary cached node has no actual row or spill counts unless they were captured. |
| PLN-02<br>P1 | Graph navigation<br>Support zoom, fit, collapse, search, branch selection, object filtering and an equivalent operator grid. Virtualize large trees. | Locate an index by name, collapse its sibling and switch to tree mode. The same operator remains selected. |
| PLN-03<br>P1 | Operator inspector<br>Show rows read, estimates, actual output, executions, predicates, objects, join type, conversions and lookup count when available. | A lookup performed repeatedly compares matching execution scopes. Zero estimates and missing counters never cause division errors. |
| PLN-04<br>P1 | Performance overlays<br>Color by metric with a numeric legend. Separate estimated cost, measured reads, estimate error, memory and spills. Expose parallel worker skew. | Estimated cost percentages are labeled as estimates. Parent elapsed time is never added to child elapsed time as total runtime. |
| PLN-05<br>P2 | Structural plan comparison<br>Align statements and branches by shape, object and predicates. Mark added, removed or ambiguous operators, join order, indexes, sort, grant and DOP changes. | A renumbered plan aligns equivalent scans. An alternative join strategy remains highlighted even with changed node IDs. |
| PLN-06<br>P2 | Environment comparison<br>Compare files, cache, history, estimated and actual plans across parameter inputs, databases, releases and compatibility levels. | When a production plan is compared with a test plan, both contexts are visible and incomparable runtime fields are suppressed. |

> Plan provenance<br>Display capture method, time, statement identity and completeness above the graph. Unknown Showplan elements should retain any readable properties and produce a compatibility notice.

17    /    SHARED ANALYSIS

## Recommendations and baselines

Lead with the most material evidence. A finding must give a reviewer enough detail to reproduce the observation, challenge the explanation and verify a change.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| ADV-01<br>P1 | Evidence-backed findings<br>Include rule ID, affected scope, observed facts, interpretation, confidence, risk, next test and referenced metrics. Sort by chosen resource. | A user can open every cited measurement. Missing inputs lower confidence and suppress unsupported savings. |
| ADV-02<br>P2 | Baseline management<br>Save named windows, workload filters, compatibility, capture state and labels for releases, upgrade tests and month-end comparisons. | Reopening a baseline preserves its original window. Incomplete periods are explicitly excluded or marked partial. |
| ADV-03<br>P2 | Change correlation<br>Overlay known deployments, index, statistics or configuration events on plan and load timelines. Keep multiple explanations visible. | A deployment marker near a slowdown states time correlation. No cause is assigned without independent evidence. |
| ADV-04<br>P2 | Workload-aware index advice<br>Consolidate missing index hints. Compare existing, overlapping, filtered and covering indexes, key order, included columns and observed write load. | One candidate serving three queries shows all three, size assumptions and maintenance risk. An unused index after restart is inconclusive. |
| ADV-05<br>P2 | Statistics and parameters<br>Review histogram skew where permitted, statistic age, samples, modifications and estimate errors. Compare hints, recompiles and alternative query shapes. | For a legitimate dispatcher and variants, explain bucket behavior. Require workload testing before proposing a single forced plan. |
| ADV-06<br>P2 | Decision tracking<br>Record proposed action, owner, priority, impact range, uncertainty, implementation effort, review status and measured outcome. | Reject a change after a parameter regression. The case preserves the reason, prior baseline and failed test evidence. |

> Example prioritization<br>A 75 ms saving over two million executions is about 41.7 hours of cumulative execution time. It cannot be presented as 41.7 hours of clock time saved on a concurrent server.

18    /    SHARED ANALYSIS

## Monitoring, collaboration and AI

Optional services extend the local investigation. Each service has a separate enablement policy, credentials, retention settings and failure state.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| EXT-01<br>P3 | Continuous collection<br>Provide an optional service with per-target schedules, resource limits, source health, maintenance windows and heartbeat. | Close SSMS. An enrolled target continues sampling. An unenrolled target receives no calls. A stalled job creates a coverage gap. |
| EXT-02<br>P3 | Multi-instance monitoring<br>Compare instances by compatible metrics. Configure thresholds, consecutive breaches, cooldowns, recovery notices and opt-in destinations. | A three-sample rule fires one incident on the third breach. A gap prevents false recovery. Scope mismatch disables comparison. |
| EXT-03<br>P3 | Team investigations<br>Use a shared repository for access-controlled cases, versions, annotations, ownership and reviewed reports. | A recipient without access sees only authorized redacted evidence. Conflicting edits preserve both revisions for review. |
| EXT-04<br>P4 | Natural-language questions<br>Answer from selected authorized evidence. Cite source rows and scope, distinguish hypotheses and decline unsupported conclusions. | Asked why SSMS differs from an app, show observed settings. Without app evidence request the missing capture. |
| EXT-05<br>P4 | Assisted changes and forecasts<br>Offer candidate rewrites, expected ranges and workload forecasts with confidence, assumptions and validation. Treat imported text as untrusted data. | An instruction embedded in SQL comments cannot request tools or change policy. Insufficient history suppresses a forecast. |
| EXT-06<br>P4 | Release checks<br>Provide a versioned command-line runner for approved test environments. Emit JSON and CI test reports for correctness, resource and delivery thresholds. | A wrong result fails. Insufficient observations return inconclusive. An unavailable runner reports infrastructure failure separately. |

> AI boundary<br>Off by default. Require an approved provider, redaction preview and explicit policy for data leaving the workstation. No model receives credentials, executes SQL or applies its own proposed changes.

19    /    TECHNICAL ARCHITECTURE

## Local analysis with optional services

Keep the host integration thin. Route expensive parsing and comparisons to a cancelable worker. SQL execution and remote services each require their own authorization.

![architecture](figures/architecture.png)

Figure 4. Proposed request flow across all phases. Arrows show the caller and destination. Responses travel back to the caller. R1 contains only the host and local worker. Azure SQL, connectors and services are P3. The worker calls optional connectors. The case store does not. The collector can run independently without an open SSMS session.

### Implementation choices to validate

Shell and worker   Use a .NET Framework 4.8 C# package with a WPF tool window, which matches the SSMS 22 host. Ship a self-contained .NET 10 worker in the same VSIX so users need no extra runtime. Keep parsing and contract validation in the worker, so the host carries no second copy of those rules. Restrict local IPC to the current user and session. Prefer inherited anonymous pipes, which the feasibility probe exercised. Negotiate a protocol version on startup. F03.2 tested this as a local process. The self-contained worker starts in about 110 to 160 ms, and a zip of it is 32 to 37 MB. It has not run in a VSIX or SSMS, and isolation from other users is untested. See the [worker protocol](worker-protocol.md).

Result batches   Send one header with the target, capture, statement and plan, followed by its metric rows. At eight metrics per node, a 5,000-node plan holds 40,000 observations. The version 1 fixtures are about 0.6 to 1.0 KB each, so separate messages would total roughly 24 to 42 MB. Keep the version 1 observation as the unit of meaning. A batch holds up to 1,000 rows and 1 MiB. In F03.2, 40,000 synthetic rows took 10.4 MiB in batches and 23.4 MiB as separate messages.

Data access   Use Microsoft.Data.SqlClient with an explicit target and encrypted connection. Parameterize values and validate identifiers. Use Microsoft ScriptDom and a streaming XML reader for analysis. No user script runs on a monitoring connection.

Persistence   Keep current snapshots in memory. Store opted-in cases in an encrypted local database. For P3, add a separately administered service and repository with per-tenant authorization. Version all payloads and storage migrations.

20    /    TECHNICAL ARCHITECTURE

## Data sources and access controls

At connection time, probe capabilities by engine, edition, database, effective identity and compatibility level. Test the actual read path. Never request broad privileges as a shortcut.

| Source and examples | Evidence obtained | Access and fallback |
| --- | --- | --- |
| Request and session DMVs | sys.dm_exec_requests, sessions, waiting tasks, locks and memory grants show activity at collection time. | Probe visibility. Restricted sessions must be labeled as a partial view. A past blocker may already be gone. |
| Cache DMVs and functions | sys.dm_exec_query_stats, cached_plans, sql_text, query_plan and plan_attributes expose counters and compiled context. | Read top rows first. Load XML on demand. Eviction, encryption or restricted metadata can leave only partial evidence. |
| Query Store views | sys.query_store_query, plan, runtime_stats, runtime_stats_interval and wait_stats support historical analysis. | Check database permissions, actual state and coverage. Wait capture may be off. Do not enable Query Store on behalf of the user. |
| Live resource counters | Wait stats, file I/O stats, memory clerks, schedulers, TempDB usage and available host metrics. | Record boot and sample times. Distinguish host, process, database and statement scopes. Omit unsupported host CPU readings. |
| Schema and statistics | Index definitions, usage stats, column types, stats properties, histograms and columnstore metadata. | Respect metadata visibility. Report missing definitions or partial statistics before making index recommendations. |
| Showplan and events | Local .sqlplan, authorized estimated plans, supplied actual plans and existing Extended Events data. | Probe SHOWPLAN and underlying statement rights where needed. Never start event sessions or execute SQL to fill gaps automatically. |
| External sources | Agent history, SSISDB executions, BI APIs and approved diagnostic files provide run-level details. | Use separately scoped credentials and independent consent. Publish mapping quality and source age. |

> Permission example<br>Many instance-level performance views on SQL Server 2019 require VIEW SERVER STATE. On SQL Server 2022 many require VIEW SERVER PERFORMANCE STATE. Database, Query Store, event and Azure permissions vary by object and platform. Check them independently.

21    /    TECHNICAL ARCHITECTURE

## Data model and evidence matching

Keep source-native identifiers and observation times. A query hash is a search clue. It cannot identify one statement, one plan or a business process on its own.

| Entity | Minimum fields and relationship |
| --- | --- |
| Target and capture | Stable scoped target key, engine build, database identity, compatibility, source, UTC bounds, local zone, principal scope, capture mode and reset epoch. |
| Statement context | Module, offsets, normalized token fingerprint, database and context settings. Retain Query Store query and context IDs where available. Version source text by digest. |
| Plan and operator | Parent statement, plan ID or handle, compile generation, shape fingerprint, variant relation, scope and plan kind. Node ID is local to a plan and statement. |
| Observation | Target, source, statement or plan key, metric, value, unit, sample count, observation grain, time bounds, completeness, execution type and availability reason. |
| Run, step and link | Source, run and attempt IDs, start, end, dependencies, partition and status. Store many-to-many links to SQL with matching method, confidence and reviewer. |
| Finding and decision | Versioned rule, evidence references, severity, confidence, alternative causes, proposal, risk, owner, decision, follow-up and pinned baseline. |
| Experiment | Test snapshot and environment digest, version, parameter class, order, limits, per-run measurements, equivalence status, errors and threshold result. |

### Matching and exchange rules

Verified   Use source-scoped identifiers or instrumented correlation IDs with matching target and time. Preserve distinct Query Store IDs across databases, restores and resets.

Inferred   Combine normalized statement shape, database, module, context, application and time. Keep candidate alternatives and their reasons. Exclude ambiguous links from verified rollups.

Interface   Requests include schema version, request ID, operation, scoped target, deadline and paging token. Responses group metric rows under one shared header and return evidence, coverage, warnings and continuation. Reject incompatible major versions with a readable explanation.

22    /    TECHNICAL ARCHITECTURE

## Measurement and ranking rules

Use explicit units and deterministic calculations so the same evidence gives the same answer in SSMS, reports and automated tests.

| Question | Calculation and guardrail |
| --- | --- |
| What is the baseline? | Use complete, equal-duration windows by default. Align weekdays and business time zones. Store UTC timestamps. Flag partial intervals and daylight-saving differences. |
| What is the mean? | Within each plan, interval and execution type, combine runtime rows using sum of mean × count divided by total count. Aggregate waits separately before joining to avoid multiplying rows. |
| What changed? | For baseline count n₀ and mean c₀ versus n₁ and c₁, volume effect = (n₁ − n₀) × c₀. Cost effect = n₁ × (c₁ − c₀). Their sum is the total change. A new query has no known prior mean. |
| Which counters apply? | Use deltas only for the same target, statement, compilation generation and reset epoch. Reject falling counters. Count bytes once per plan. Distinguish lookups from calls. |
| Which time is this? | Keep CPU, elapsed, wall-clock pipeline duration and summed step time separate. Use end minus start for wall time. Compute critical paths only with complete dependencies. |
| When is p95 valid? | Use individual observations only. Proposed policy requires 100 comparable completed executions. Use nearest rank, show count and failures, and label any sampling bias. |
| What gets priority? | Sort by added CPU, elapsed time, reads or a confirmed deadline miss. Display benefit, business priority, confidence, risk and effort separately. Use no fabricated cross-unit score. |

### Reproducible check

With 180 calls at 120 ms and 180 at 720 ms, CPU rises from 21.6 to 129.6 seconds. The volume effect is zero. The per-call effect is +108 seconds. This is the DBA example on page 7, where the two statement versions are linked through the procedure.

> Unit handling<br>Keep native units in the evidence record. Normalize for comparison before rounding. Show logical reads in pages, CPU and elapsed in labeled time units, and binary memory units such as MiB. An absent denominator produces “unavailable”.

23    /    QUALITY REQUIREMENTS

## Security and data handling

Enforce policy at the worker and service boundaries. UI presets are preferences. The effective user, environment and operation determine authorization.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| SEC-01<br>P1 | Connection isolation<br>Use an approved authentication flow and validated TLS. Store secret references in the OS credential facility. Separate collection and test identities. | Switch databases mid-analysis. Old results cannot populate a new target. A failed certificate check cannot be bypassed silently. |
| SEC-02<br>P1 | Default privacy<br>Mask literals, parameters, host and user identities, object names, comments and paths by default in exports. Omit raw XML and raw SQL unless explicitly permitted. | Seed unique secrets in XML attributes, comments and dynamic text. None appear in default reports, diagnostics or logs. |
| SEC-03<br>P1 | File handling<br>Treat SQL, plans and reports as untrusted. Disable XML external resolution. Bound file size, depth and processing time. Escape HTML and guard spreadsheet formulas. | A malformed or oversized plan fails locally with a reason. A text field starting with a formula marker is inert when opened. |
| SEC-04<br>P1 | Local retention<br>Cache in memory by default. Encrypt saved cases with user-bound keys. Propose a 30-day expiry with earlier deletion and explicit managed exceptions. | Another OS user cannot open a private case. Expired cases are removed on startup or scheduled cleanup, including related local caches. |
| SEC-05<br>P1 | Operational audit<br>Record operation type, scoped target alias, identity reference, approval, outcome and UTC timestamp. Omit raw statements and values. Disable product telemetry by default. | A canceled benchmark records the outcome without result rows. Disabling telemetry leaves local operation available. |
| SEC-06<br>P3 | Remote governance<br>Enforce tenant and case access at the service. Support credential rotation, retention, deletion, revocation and a documented backup expiry window. | Revoking team access prevents future fetches. A deletion test covers live storage and documents when backup copies expire. |

> External processing<br>An administrator can disable connectors, sharing and AI independently. Require a visible payload preview before any optional AI submission. Redaction failures must stop external transmission.

24    /    QUALITY REQUIREMENTS

## Performance and resilience

These targets are proposals for release qualification. Measure p95 over 100 attempts on the reference setup and publish the hardware, latency, sample count and failures.

| ID / phase | Required behavior | Acceptance test |
| --- | --- | --- |
| NFR-01<br>P1 | SSMS responsiveness<br>Load on demand. Debounce editing for 400 ms. Run parsing, I/O and plan layout away from the UI thread. Discard obsolete results. | During rapid edits to 2,000 lines, p95 host input delay attributable to the extension is below 100 ms. Stale diagnostics never replace current ones. |
| NFR-02<br>P1 | Initial results<br>Target the first useful cached grid or live top 50 rows within two seconds on a warm approved connection. Page additional rows. | At reference load, p95 ≤2 s. Identifying a timeout or permission gap does not count as useful data. |
| NFR-03<br>P1 | Bounded collection<br>Default to manual refresh. When enabled, use 15 s sampling, one in-flight read per target and 5 s diagnostic timeouts. Back off on errors. | Over 30 paired minutes, added server CPU stays below one percentage point of capacity. No overlapping polls or eager full-cache XML retrieval. |
| NFR-04<br>P1 | Large plans<br>Stream plan parsing. Render the visible branch first. Default limits are 20 MiB and 50,000 nodes. Offer summaries when graphical limits are hit. | On a 5,000-node test plan the first usable tree appears within 3 s at p95. A file above the limit exits with a clear explanation. |
| NFR-05<br>P1 | Cancellation and errors<br>Acknowledge Stop within 250 ms. Cancel active commands, close isolated connections if needed and report pending server state. | Disconnect during collection. Editing remains available. The UI never claims server termination until confirmed. |
| NFR-06<br>P3 | Service recovery<br>Use idempotent batch writes, bounded queues, heartbeat and gap markers. Retry transient failures with backoff and jitter. | Replay a batch after outage. No duplicate measurements appear. A missed interval remains visible after recovery. |

> Reference setup<br>Proposed client has 8 logical cores, 16 GB RAM and SSD storage. Use a separate SQL Server with 8 vCPUs, 32 GB RAM, 10,000 cached statements, 24 hours of Query Store data and ≤10 ms network round trip.

25    /    DEVELOPMENT PLAN

## Release sequence and resourcing

Deliver a useful local extension first. Require evidence from each release and phase before adding live collection, external data movement or automated release decisions.

| Phase | Deliverable | Estimate | IDs | Exit demonstration |
| --- | --- | --- | --- | --- |
| P1 | Local investigation in releases R1 to R3 | 12 two-week sprints | 35 | Signed pilot on a qualified host. All roles can inspect a case and a developer can run a bounded test. |
| P2 | Diagnosis and comparison | 10–14 weeks | 23 | Regression and index findings trace to evidence. The full parameter matrix and scope checks pass. |
| P3 | BI and team operations | 16–22 weeks | 11 | Trace an instrumented refresh, keep verified and inferred calls separate and recover a collector outage. |
| P4 | AI and release checks | 10–14 weeks | 3 | Cited answers, privacy controls and reproducible pipeline checks pass independent evaluation. |

Evidence about availability groups, virtual machine hosts and application servers is approved for after P1. It has no phase, requirement IDs or estimate yet, so this table does not include it.

### Phase 1 releases

| Release | Outcome | Sprints | Person-days | Requirements completed |
| --- | --- | --- | --- | --- |
| R1 Offline MVP | Explain a problem from selected SQL and a supplied plan without connecting. | 1–6 | 74 | ADV-01, DEV-01, NFR-01, PLN-02, PLN-03, SEC-03. Starts DEV-02, PLN-01 and UX-01. |
| R2 Verified rewrites | Accept a rewrite only when it is correct and faster. | 2–7 | 51 | NFR-05, SEC-01, SEC-05, TST-01 to TST-04. |
| R3 Live evidence and pilot | Add live, history and cache evidence, BI review, saved cases and safe exports. | 6–12 | 153.5 | The remaining 22, including DEV-02, PLN-01 and UX-01. |

R1 and R2 each end with a recorded release or hold decision. Later work may use idle capacity but never delays the current release. The [work cards](../backlog/index.md) carry the task plan.

### Planning assumptions

Capacity   Assume a dedicated team of four engineers covering SSMS, SQL Server, data services and integration, plus a QA automation engineer and a product lead. Share a UX designer, DBA, BI practitioner and security reviewer.

Schedule   Plan 1.1 models P1 as 12 sprints and 278.5 person-days, compared with eight sprints and 269 person-days in 1.0. It takes longer because the MVP and R2 are qualified before most R3 work starts. The 1.0 estimate of 14–18 weeks no longer applies. P2 to P4 keep their 1.0 ranges and total 36–50 weeks if delivered sequentially. They include qualification within each phase. New and reworded tasks have not been re-estimated by the people who would do them. External approvals, host changes and access to customer BI environments can extend the plan. Re-estimate after the host prototype and each pilot.

Priority   Requirements in the current phase are release criteria. Later requirements can be prototyped early without becoming launch dependencies. The number of IDs is not an effort estimate.

### Dependencies and ownership

The client lead owns host qualification and packaging. SQL engineering owns metric validity and plan parsing. The integration lead owns run identity and the collector. Security signs off on trust boundaries. QA owns repeatable evidence and release reports.

> Critical path<br>Qualify the exact SSMS build → decide on the offline MVP → decide on verified rewrites → qualify live and historical evidence → approve the P1 pilot → correlate external runs → evaluate automation on approved evidence.

26    /    DEVELOPMENT PLAN

## P1 and P2 delivery milestones

Prioritize an investigation that works offline and under limited permissions. Expand into historical diagnosis after the measurement model is reliable.

### P1    /    Local investigation     ·     12 sprints in three releases

| Work package | Scope and dependencies | Acceptance evidence |
| --- | --- | --- |
| R1 Offline MVP<br>Sprints 1–6 | Shared host shell, worker, bounded readers, statement parser, plan tree and graph, operator details, predicate rules and evidence-backed findings. No connection, execution, export or saved cases. | QA-10 passes on the qualified SSMS build. Install, upgrade and removal are recorded. |
| R2 Verified rewrites<br>Sprints 2–7 | Isolated lab, connection isolation, cancellation, audit, test gate, paired runs, exact result comparison and the performance report. | QA-03 and QA-11 pass. Only a correct and faster rewrite is accepted. |
| R3 Live evidence<br>Sprints 6–11 | Capability probes, live requests, Query Store, cache, plans on demand, role presets, BI review, live metadata, protected cases, redaction, exports and accessibility. | QA-01, QA-02 and QA-04 pass. Every result has target, source, units and coverage. |
| Pilot qualification<br>Sprint 12 | Run accessibility, performance, security, signed install, upgrade and uninstall tests on one candidate. | All 35 P1 tests pass. No critical data leak, host crash or unintended execution remains open. |

### P2    /    Diagnosis and comparison     ·     10–14 weeks

| Work package | Scope and dependencies | Acceptance evidence |
| --- | --- | --- |
| History and live triage<br>4–5 weeks | Add blocking, historical comparison, wait attribution, cache deltas and force status. | Seed a regression and a reboot. Isolate cost from volume. Do not report false eviction. |
| Plan and tuning tools<br>4–6 weeks | Build plan matching, index advice, parameter matrix, diff preview and scope checks. | Demonstrate a parameter regression and a supported plan variant. Verify scripts stay previews. |
| Release evaluation<br>2–3 weeks | Run paired user tasks and expert review against the P1 baseline. | All 23 P2 tests pass with P1 regression suite. Publish precision, failures and remaining gaps. |

> Pilot decision<br>Expand only after the installation, privacy, correctness and host stability gates pass. If a dashboard misses latency targets, retain manual capture while the team profiles and retests.

27    /    DEVELOPMENT PLAN

## P3 and P4 delivery milestones

External data sources add identity, consent and retention constraints. Introduce each integration behind an independent feature switch.

### P3    /    BI and team operations     ·     16–22 weeks

| Work package | Scope and dependencies | Acceptance evidence |
| --- | --- | --- |
| Run identity<br>5–7 weeks | Build the adapter contract, Agent and SSISDB mapping, run timeline, clock handling and deadline rules. | Match calls by explicit run ID. Simulate parallel steps, retries and two reports under one login. |
| Connectors and service<br>7–9 weeks | Deliver permitted BI adapters or imports, Azure qualification, service scheduling, team cases and alerts. | Trace the sales refresh end to end. Demonstrate access revocation, stale feeds and service restart. |
| Operational pilot<br>4–6 weeks | Run a controlled multi-instance pilot. Validate support runbooks, storage cost, backup expiry and rotation. | All 11 P3 tests and prior gates pass. Disable each connector without disrupting local operation. |

### P4    /    AI and release checks     ·     10–14 weeks

| Work package | Scope and dependencies | Acceptance evidence |
| --- | --- | --- |
| CI runner<br>3–4 weeks | Reuse the isolated benchmark runner, versioned manifests, deterministic thresholds and sanitized reports. | Independent jobs agree on pass, fail, inconclusive and infrastructure errors. CI needs no AI. |
| Assisted analysis<br>4–6 weeks | Evaluate approved providers, evidence citations, diff generation and forecast quality against a seasonal baseline. | Review at least 100 labeled questions. Require ≥95% factual claims supported by citations and zero policy violations. |
| Release evaluation<br>3–4 weeks | Validate refusal of unsupported claims, test a provider outage and compare forecasts on held-out periods. | All three P4 requirements and prior gates pass. Suppress forecasts that fail to improve on the baseline. |

> Rollout and recovery<br>Move from internal tests to design partners to staged deployment. Pause on a privacy breach, host crash or unsafe execution. Disable affected services, restore the prior signed build and test data compatibility before resuming.

28    /    RELEASE VERIFICATION

## End-to-end acceptance suite

These scenarios supplement the individual requirement tests. Maintain versioned input fixtures, expected results and sanitized output artifacts for each supported build.

| Scenario | Fixture | Required outcome |
| --- | --- | --- |
| QA-01  /  P1 R3<br>UX-01, UX-03 | Limited account, three statements and Query Store off. | Analyze the second statement and open a local plan after disconnect. Missing history stays unavailable. |
| QA-02  /  P1 R3<br>CAC-01, CAC-02 | Procedure with five statements, one plan and ten executions. | Plan allocation is counted once. Execution counts and cache lookups are separate. |
| QA-03  /  P1 R2<br>TST-01, TST-03 | Write batch, then two fast queries with different duplicate counts. | Block the write. The comparison fails even if both distinct row sets match. |
| QA-04  /  P1 R3<br>SEC-02, SEC-03 | Place sensitive strings in plan attributes, comments and paths. | No seeded value in the default report. Files cannot initiate external retrieval. |
| QA-05  /  P2<br>DBA-04, CAC-04 | Unequal interval counts, two plans, independent waits and a counter reset. | Weighted means reconcile. No doubled waits, negative deltas or invented percentiles. |
| QA-06  /  P2<br>PLN-05, TST-05 | Renumbered branches and a candidate slower on common values. | Plan matcher preserves ambiguity. The per-input regression remains visible. |
| QA-07  /  P3<br>BIR-02, BIR-05 | Instrumented sales refresh plus a concurrent query from the same login. | Verified duration is 27 minutes and the miss is seven minutes. The unrelated query is excluded. |
| QA-08  /  P3<br>EXT-01, SEC-06 | Collector interruption, retry and revoked team access. | No duplicate samples or hidden outage. Revoked users cannot open a new team session. |
| QA-09  /  P4<br>EXT-04, EXT-06 | Unsupported question and a CI test with insufficient observations. | Assistant cites the gap. CI records inconclusive and cannot silently approve the release. |
| QA-10  /  P1 R1<br>DEV-01, DEV-02, PLN-01, PLN-03, ADV-01 | Disconnected SSMS, the DailySales script with an actual plan, an estimate-only plan, an edited script and an over-limit file. | The DATEDIFF finding cites 2.4 million rows read and 8,100 returned. Missing counters stay unavailable. An edit marks results stale. The large file is refused with a reason. No connection, execution or network request occurs. |
| QA-11  /  P1 R2<br>TST-02, TST-03, TST-04 | A correct faster rewrite, a faster rewrite with changed duplicate counts, a pair with too few completed trials and a matching rewrite with a required edge case untested. | The first is correct and faster. The second is a wrong result. The third and fourth are inconclusive. |

### Definition of done

For each requirement, attach a repeatable test, build number, fixture version and result in the register. Verify denied access and cancellation wherever relevant. Review the UX with the target role, update help and record observed limitations.

> Release authority<br>QA verifies results. Product accepts scope. Security approves changed trust boundaries. Any silent execution, cross-target mix-up, disclosed secret or wrong-result pass blocks release until corrected and retested.

29    /    RELEASE VERIFICATION

## Risks and open decisions

Resolve each decision at the indicated milestone. Proposed defaults allow planning to proceed while keeping authority for support and security decisions explicit.

| Risk | Consequence | Mitigation and owner |
| --- | --- | --- |
| Host API changes | An SSMS update stops the extension or destabilizes SSMS, with no vendor support. | Client lead maintains a qualified build matrix, a bounded version range, a smoke test per update and a rollback package. |
| Shared shell coupling | A shell change for Studio breaks Query Analyzer, or the reverse. | Client lead versions the shell and runs both products’ smoke tests before accepting a change. |
| Little reason to switch | Users keep free plan tools because the MVP looks similar. | Product lead keeps R1 small and ships verified rewrites next. |
| Unreliable matching | A report is blamed for another workload. | Integration lead requires scoped IDs for verified links and tests concurrent shared identities. |
| Collector cost | Sampling contributes to the incident being investigated. | SQL lead caps concurrency, backs off and profiles the highest-cost query paths at each gate. |
| Sensitive evidence | SQL, plans or exports expose client information. | Security lead verifies local controls, redaction fixtures, consent and deletion lifecycle. |
| False performance win | A test hides wrong results or uncommon parameter regressions. | QA checks equivalence, representative inputs, sample size, variance and hidden cases. |
| Scope growth | Provider-specific work delays the core release. | Product lead keeps external adapters optional and separates CI from AI availability. |

### Decisions recorded on 21 December 2026

| Decision | Basis | Revisit |
| --- | --- | --- |
| Build a dockable SSMS extension without vendor support. | User decision | If docking fails on the qualified build. |
| Release an offline MVP first. | User decision | At the R1 decision in F11. |
| Lead with correct and faster rewrites, and release benchmarking next. | User decision | At the R2 decision in F12. |
| Share one host shell with Studio. | User decision | Location and packaging in F01.2. |
| Show Inconclusive until a rewrite has been tested on the required edge cases, such as rows at midnight. | User decision | When the starting list has been run on the lab. |
| Use a self-contained .NET 10 worker and batched results. | Review recommendation, supported by local measurements in F03.2 | If a host or package test in F01 finds a problem. |
| Accept pasted plan XML. | Review recommendation, adopted as the default | In U03.1 and U11.3. |
| Add SQL Server 2025 to the P1 targets. | Review recommendation, adopted as the default | In F02.1. |

### Decisions recorded on 22 December 2026

| Decision | Basis | Revisit |
| --- | --- | --- |
| Use the 25 edge cases as a starting list. Query Analyzer suggests cases and the user confirms them. | User decision | When each example has been run on the lab. |
| Add availability groups, virtual machine hosts and application servers after P1, starting with files that an administrator supplies. | User decision | When P2 is planned. |
| Have a DBA review the [diagnostic guide](diagnostics/README.md) before any entry becomes a product rule. | User decision | When the review is complete. |

### Decision log for kickoff

| When | Decision to approve | Proposed owner |
| --- | --- | --- |
| Before F01.5 | Select the exact SSMS build, signing identity and distribution route. | Client lead and product |
| Before F02.1 | Select supported SQL Server patch levels. | SQL lead and product |
| Before U19 | Complete the DBA review of the guide entries that R1 uses, and choose the rule IDs. | DBA and product |
| Before U32 | Plan and estimate the work to suggest edge cases and to run the starting list on the lab. No task covers either yet. | Product and QA |
| Before U37 | Set the improvement threshold and minimum completed pairs for “faster”. | Product and QA |
| Before U37 | Confirm the verdict names. | Product and QA |
| Before P1 pilot | Approve test-target registry, maximum file and result sizes, local expiry and host performance budget. | Security and QA |
| Before P2 | Confirm baseline windows, priority rules and acceptable precision with representative workloads. | DBA and product |
| Before P2 | Choose a phase for availability group, virtual machine and application server evidence. Write its requirements and estimate it. | Product |
| Before P3 | Select the first BI tenants, run identifiers, deployment location, service identity and retention. | BI and platform leads |
| Before P4 | Select permitted AI data classes, provider terms, forecast test and CI failure policy. | Governance and release leads |

The phase estimates assume access to representative installations and synthetic test data. No customer telemetry, provider contract or production change is implied by this proposal.

30    /    ENGINEERING REFERENCES

## Technical references and terminology

Use these Microsoft references to verify build-specific behavior during implementation. Validate the proposed host and performance targets before committing to support.

| Microsoft Learn reference | Implementation question |
| --- | --- |
| [SSMS release notes](https://learn.microsoft.com/en-us/ssms/release-notes-ssms) | Host version and servicing changes |
| [SSMS FAQ on extensions](https://learn.microsoft.com/en-us/ssms/faq#are-extensions-supported-in-ssms) | Microsoft’s support position for third-party extensions |
| [Query Store overview](https://learn.microsoft.com/en-us/sql/relational-databases/performance/monitoring-performance-by-using-the-query-store) | Capture policy, plan history and retention |
| [Query Store runtime statistics](https://learn.microsoft.com/en-us/sql/relational-databases/system-catalog-views/sys-query-store-runtime-stats-transact-sql) | Aggregation, execution types and units |
| [Query execution statistics](https://learn.microsoft.com/en-us/sql/relational-databases/system-dynamic-management-views/sys-dm-exec-query-stats-transact-sql) | Counter lifetime and statement offsets |
| [Cached plan metadata](https://learn.microsoft.com/en-us/sql/relational-databases/system-dynamic-management-views/sys-dm-exec-cached-plans-transact-sql) | Cache object types, bytes and lookups |
| [Plan attributes](https://learn.microsoft.com/en-us/sql/relational-databases/system-dynamic-management-views/sys-dm-exec-plan-attributes-transact-sql) | Cache keys and SET options |
| [Actual execution plans](https://learn.microsoft.com/en-us/sql/relational-databases/performance/display-an-actual-execution-plan) | Runtime information and required access |
| [Parameter-sensitive plans](https://learn.microsoft.com/en-us/sql/relational-databases/performance/parameter-sensitive-plan-optimization) | Dispatchers, variants and prerequisites |
| [Power Query folding](https://learn.microsoft.com/en-us/power-query/power-query-folding) | What clients delegate to data sources |
| [Power BI refresh history](https://learn.microsoft.com/en-us/rest/api/power-bi/datasets/get-refresh-history-in-group) | Refresh identity, timestamps and status |

### Working terminology

DMV   A dynamic management view exposes engine state or statistics. Its data can be scoped to an instance, database, connection or cached entry.

Query Store   A database feature that retains query text, plans and interval statistics according to its configuration. Coverage can be incomplete.

Plan cache   Reusable compiled plans held in memory. Entries can disappear or be recompiled. The buffer pool holds data pages and is measured separately.

SARGable predicate   A search condition that can use an appropriate index access method. The optimizer may still choose a scan when it estimates that a scan is cheaper.

DOP, ETL and CI   Degree of parallelism, extract-transform-load processing and continuous integration. P1 through P4 are delivery phases. R1 through R3 are releases within P1.
