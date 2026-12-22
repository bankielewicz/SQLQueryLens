# DBA review sheet

For the DBA who reviews the [diagnostic guide](README.md). Thank you for doing this. No entry becomes a product rule until you have checked it.

Claude agents wrote the guide from articles by Microsoft and recognized SQL Server experts. Other agents compared each cited claim with its source. That shows that the guide repeats its sources correctly. It does not show that the advice is right, complete or safe on a real server. That is what we need from you.

Query Analyzer will use the entries to explain evidence to a user. It only reads. It never ends a session, clears a cache, starts a trace, fails over or changes a setting.

## How to review

For each row, write one verdict and, if needed, a short comment.

| Verdict | Use it when |
| --- | --- |
| Agree | You would say this to a colleague |
| Change | It is wrong, incomplete, out of date or too strong. Say what to change |
| Remove | It would mislead someone or cause harm |
| Not sure | It is outside your experience. Another reviewer should check it |

Look for these first:

1. **Harm.** Could someone cause an outage or lose data by following it?
2. **Statements without a source.** These are general practice or our own reasoning. The tables name them. Some sourced statements also contain an unsourced sentence, so read the whole entry.
3. **Versions.** Is it true for SQL Server 2019, 2022 and 2025?
4. **Gaps.** Which common cause or first check is missing?

Reviewer:

Date:

SQL Server versions you work with:

## Part 1. Needed first, before U19

R1 uses these to explain plans.

### Reading a plan

| Entry | Statements without a source | Verdict | Comment |
| --- | --- | --- | --- |
| [DG-60](rewrite-checks.md#dg-60-cost-percentages) Cost percentages | Usually means | | |
| [DG-61](rewrite-checks.md#dg-61-operator-times) Operator times | Do not do | | |
| [DG-62](rewrite-checks.md#dg-62-many-rows-read-few-returned) Many rows read, few returned | Evidence, Often misread as, Check next, If confirmed | | |
| [DG-63](rewrite-checks.md#dg-63-estimated-rows-far-from-actual-rows) Estimated rows far from actual rows | Evidence, Check next | | |
| [DG-64](rewrite-checks.md#dg-64-hidden-type-conversions) Hidden type conversions | Evidence, R1 limit | | |
| [DG-65](rewrite-checks.md#dg-65-missing-index-suggestions) Missing index suggestions | Usually means, Check next | | |
| [DG-66](rewrite-checks.md#dg-66-one-query-several-plans-or-very-uneven-times) One query, several plans or very uneven times | Usually means | | |

### Query patterns

See [the table](rewrite-checks.md#query-patterns-worth-a-finding).

| Pattern | Verdict | Comment |
| --- | --- | --- |
| Function around a column | | |
| `LIKE` starting with a wildcard | | |
| Scalar function | | |
| Table variable | | |
| Common table expression used twice | | |
| `NOLOCK` | | |
| Cursor with default options | | |
| `MERGE` | | |
| Join plus `DISTINCT` to test existence | | |

## Part 2. Needed before the edge cases become required

The [starting list](rewrite-checks.md#starting-list-of-edge-cases) is approved, but no example has been run in SQL Server. Check the expected results, and say which common mistakes in a rewrite are missing. Each example will also be run on a test server.

| Edge case | Verdict | Comment |
| --- | --- | --- |
| Next midnight | | |
| Last day cut short | | |
| End of day rounds up (`datetime`) | | |
| Last fraction of a second (`datetime2`) | | |
| Last possible date | | |
| Time zone offset dropped | | |
| `NULL` in a `NOT IN` list | | |
| `NULL` on the left of `NOT IN` | | |
| "Everything else" with `NULL` | | |
| Outer join filter moved | | |
| Counting an outer join | | |
| Total repeated by a join | | |
| Average with `NULL` | | |
| Total of nothing | | |
| `EXISTS` turned into a join | | |
| `DISTINCT` added to repair it | | |
| `UNION` and `UNION ALL` | | |
| Running total with equal dates | | |
| `LAST_VALUE` | | |
| Upper and lower case | | |
| Trailing space | | |
| Text compared with a number | | |
| Whole-number division | | |
| Lost decimal places | | |
| `ISNULL` and `COALESCE` | | |

Check how the guide handles [situations without a fixed answer](rewrite-checks.md#situations-without-a-fixed-answer):

| Situation | Verdict | Comment |
| --- | --- | --- |
| `TOP`, paging or `ROW_NUMBER` with ties | | |
| No `ORDER BY` | | |
| `NEWID()` or similar anywhere in the query | | |
| Subquery inside `COALESCE` | | |
| `ANSI_NULLS` off | | |
| `LIKE` with `%`, `_` or `[` in the value | | |
| Current date or time in the query | | |

Also read [Always include](rewrite-checks.md#always-include), [Comparing two results](rewrite-checks.md#comparing-two-results) and [Comparing speed fairly](rewrite-checks.md#comparing-speed-fairly).

| Section | Verdict | Comment |
| --- | --- | --- |
| Always include | | |
| Comparing two results | | |
| Comparing speed fairly | | |

## Part 3. SQL Server symptoms, for R3 and P2

| Entry | Statements without a source | Verdict | Comment |
| --- | --- | --- | --- |
| [DG-01](sql-server.md#dg-01-high-processor-use-or-sos_scheduler_yield) High processor use or SOS_SCHEDULER_YIELD | Do not conclude, If confirmed | | |
| [DG-02](sql-server.md#dg-02-parallelism-waits-cxpacket-cxconsumer-and-cxsync) Parallelism waits: CXPACKET, CXCONSUMER and CXSYNC | Usually means, Check next, If confirmed | | |
| [DG-03](sql-server.md#dg-03-threadpool-no-worker-threads-left) THREADPOOL: no worker threads left | Also consider, If confirmed | | |
| [DG-04](sql-server.md#dg-04-resource_semaphore-queries-waiting-for-memory) RESOURCE_SEMAPHORE: queries waiting for memory | Often misread as, If confirmed | | |
| [DG-05](sql-server.md#dg-05-grants-that-are-too-large-or-too-small-and-spills) Grants that are too large or too small, and spills | Evidence, Often misread as, Check next, Do not conclude | | |
| [DG-06](sql-server.md#dg-06-low-page-life-expectancy) Low page life expectancy | Usually means, Check next, Proposal | | |
| [DG-07](sql-server.md#dg-07-memory-taken-by-something-else) Memory taken by something else | Usually means, Often misread as, Check next, Do not conclude | | |
| [DG-08](sql-server.md#dg-08-plan-cache-full-of-single-use-plans) Plan cache full of single-use plans | Evidence, Usually means, Check next, Do not conclude | | |
| [DG-09](sql-server.md#dg-09-pageiolatch-waits-and-slow-data-files) PAGEIOLATCH waits and slow data files | Do not conclude, If confirmed, Thresholds | | |
| [DG-10](sql-server.md#dg-10-writelog-and-slow-log-writes) WRITELOG and slow log writes | Evidence, Do not conclude, If confirmed | | |
| [DG-11](sql-server.md#dg-11-error-833-io-took-longer-than-15-seconds) Error 833: I/O took longer than 15 seconds | Evidence, Often misread as, Also consider, Check next, Do not conclude | | |
| [DG-12](sql-server.md#dg-12-file-growth-and-log-fragments) File growth and log fragments | Evidence, Usually means, If confirmed | | |
| [DG-13](sql-server.md#dg-13-the-transaction-log-keeps-growing) The transaction log keeps growing | Evidence, Usually means, Do not suggest | | |
| [DG-14](sql-server.md#dg-14-pagelatch-waits-contention-on-pages-in-memory) PAGELATCH waits: contention on pages in memory | Evidence, Often misread as | | |
| [DG-15](sql-server.md#dg-15-tempdb-is-filling-up) TempDB is filling up | Evidence, Usually means, Do not conclude | | |
| [DG-16](sql-server.md#dg-16-a-blocking-chain) A blocking chain | Often misread as, Check next | | |
| [DG-17](sql-server.md#dg-17-an-idle-session-at-the-head-of-the-chain) An idle session at the head of the chain | Often misread as, Check next, Do not conclude | | |
| [DG-18](sql-server.md#dg-18-blocking-that-has-already-ended) Blocking that has already ended | Often misread as, Ask the administrator | | |
| [DG-19](sql-server.md#dg-19-lock-escalation) Lock escalation | Evidence, Often misread as, Do not conclude, If confirmed | | |
| [DG-20](sql-server.md#dg-20-schema-locks) Schema locks | Evidence, Often misread as, Check next | | |
| [DG-21](sql-server.md#dg-21-deadlocks) Deadlocks | Evidence, Usually means | | |
| [DG-22](sql-server.md#dg-22-isolation-level-and-wrong-results) Isolation level and wrong results | Evidence, Usually means | | |
| [DG-23](sql-server.md#dg-23-a-rollback-that-takes-a-long-time) A rollback that takes a long time | Evidence, Do not suggest | | |
| [DG-24](sql-server.md#dg-24-oledb-preemptive-and-backup-waits) OLEDB, PREEMPTIVE and backup waits | Backup waits | | |

| Section | Verdict | Comment |
| --- | --- | --- |
| [Permissions and versions](sql-server.md#permissions-and-versions) | | |
| [Rules for every finding](README.md#rules-for-every-finding) | | |
| [Where to start](README.md#where-to-start) | | |
| [Numbers that sources disagree on](README.md#numbers-that-sources-disagree-on) | | |

For the numbers, say which value you would show to a user, if any.

## Part 4. For after Phase 1

A cluster, virtualization or application specialist may be the better reviewer for some of these.

### Availability groups and clusters

| Entry | Statements without a source | Verdict | Comment |
| --- | --- | --- | --- |
| [DG-30](availability.md#dg-30-failover-after-a-lease-timeout) Failover after a lease timeout | Evidence, Often misread as, Check next, Do not conclude, If confirmed | | |
| [DG-31](availability.md#dg-31-failover-after-a-health-check-timeout-or-an-internal-health-error) Failover after a health check timeout or an internal health error | Evidence | | |
| [DG-32](availability.md#dg-32-a-node-left-the-cluster-or-quorum-was-lost) A node left the cluster, or quorum was lost | None | | |
| [DG-33](availability.md#dg-33-automatic-failover-did-not-happen) Automatic failover did not happen | Evidence, Usually means (part), Often misread as, Do not conclude | | |
| [DG-34](availability.md#dg-34-hadr_sync_commit-commits-waiting-for-a-secondary) HADR_SYNC_COMMIT: commits waiting for a secondary | Evidence, If confirmed | | |
| [DG-35](availability.md#dg-35-log-send-queue-changes-not-yet-sent) Log send queue: changes not yet sent | Evidence, Often misread as, Also consider | | |
| [DG-36](availability.md#dg-36-redo-queue-changes-sent-but-not-yet-applied) Redo queue: changes sent but not yet applied | Evidence, Usually means | | |
| [DG-37](availability.md#dg-37-a-database-is-suspended-or-not-synchronizing) A database is suspended or not synchronizing | Evidence, Usually means | | |
| [DG-38](availability.md#dg-38-applications-fail-or-slow-down-after-a-failover) Applications fail or slow down after a failover | Evidence | | |
| [DG-39](availability.md#dg-39-checks-that-change-with-the-technology) Checks that change with the technology | None | | |

| Section | Verdict | Comment |
| --- | --- | --- |
| [Order of work after a failover](availability.md#order-of-work-after-a-failover) | | |
| [Limits for Query Analyzer](availability.md#limits-for-query-analyzer) | | |

### Hosts and applications

| Entry | Statements without a source | Verdict | Comment |
| --- | --- | --- | --- |
| [DG-40](host-and-application.md#dg-40-the-virtual-machine-waits-for-a-processor-cpu-ready-time) The virtual machine waits for a processor (CPU ready time) | Evidence, Usually means, Thresholds | | |
| [DG-41](host-and-application.md#dg-41-short-freezes-of-the-whole-machine) Short freezes of the whole machine | Evidence, Often misread as | | |
| [DG-42](host-and-application.md#dg-42-processor-layout-and-settings) Processor layout and settings | Evidence, What to ask, Do not conclude | | |
| [DG-43](host-and-application.md#dg-43-storage-latency-by-layer) Storage latency by layer | Evidence | | |
| [DG-44](host-and-application.md#dg-44-memory-reclaimed-by-the-host) Memory reclaimed by the host | Evidence | | |
| [DG-50](host-and-application.md#dg-50-fast-in-ssms-slow-in-the-application) Fast in SSMS, slow in the application | Evidence, Do not conclude | | |
| [DG-51](host-and-application.md#dg-51-async_network_io-the-client-is-not-taking-its-results) ASYNC_NETWORK_IO: the client is not taking its results | Check next | | |
| [DG-52](host-and-application.md#dg-52-command-timeouts) Command timeouts | If confirmed | | |
| [DG-53](host-and-application.md#dg-53-connection-and-pool-timeouts) Connection and pool timeouts | Evidence, Do not conclude | | |
| [DG-54](host-and-application.md#dg-54-many-small-queries) Many small queries | Evidence, Often misread as, Do not conclude | | |
| [DG-55](host-and-application.md#dg-55-the-application-server-is-short-of-threads) The application server is short of threads | Evidence, Do not conclude | | |
| [DG-56](host-and-application.md#dg-56-linking-a-query-to-an-application) Linking a query to an application | None | | |

| Section | Verdict | Comment |
| --- | --- | --- |
| [Other platforms](host-and-application.md#other-platforms) | | |
| [What to ask for](host-and-application.md#what-to-ask-for) | | |

## Anything missing?

List problems you often see that the guide does not cover.
