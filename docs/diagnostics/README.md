# Diagnostic guide

This guide records how Microsoft and well-known SQL Server experts diagnose performance and availability problems. It turns their advice into rules that Query Analyzer can apply to evidence.

**Status:** Research, 21 December 2026. Nothing here is implemented and no example was run on a server. On 22 December the project owner approved the starting list of edge cases and the later scope below, and agreed to a DBA review. The review has not happened yet. The entry numbers and wording are still proposals.

| Page | Covers | First used in |
| --- | --- | --- |
| [Plans and rewrites](rewrite-checks.md) | Plan reading, query patterns, edge cases, fair comparison | R1 and R2 |
| [SQL Server symptoms](sql-server.md) | Waits, memory, storage, log, TempDB, blocking, deadlocks | R3 and P2 |
| [Availability groups and clusters](availability.md) | Failovers, lag, quorum | After Phase 1 |
| [Hosts and applications](host-and-application.md) | Virtual machines, connection pools, timeouts, what to ask for | Mostly after Phase 1 |
| [Sources](sources.md) | Every claim that passed review, with its author, date and limits | All |
| [DBA review sheet](review.md) | What a DBA should check before any entry becomes a product rule | Before U19 |

## Rules for every finding

These came up again and again. They matter more than any single entry.

1. **Confirm the problem first.** Every server has a top wait, including a healthy one. Ask what is slow, since when, and compared with what.
2. **Measure a period.** Most counters add up from the last restart. Take two samples and subtract [WAIT-02](sources.md#wait-02), [WAIT-04](sources.md#wait-04). Discard the period if the server restarted or a counter went down.
3. **Look at what is waiting now.** Wait totals include only finished waits [WAIT-01](sources.md#wait-01).
4. **An empty result is not good news.** The event may have expired, the permission may be missing or the feature may be off. Say which.
5. **Check the version and settings first.** Several rules changed in SQL Server 2019, 2022 and 2025.
6. **Show the other explanations.** Each entry lists some. Lower the confidence when the evidence cannot tell them apart.
7. **Name a threshold's source.** Good sources disagree. Show the value and who recommends it, not a red light.
8. **The one that waits is often not the cause** [WAIT-08](sources.md#wait-08). A deadlock victim or a blocked query may have done nothing wrong.
9. **Things that happen together are only candidates.** Matching times or program names do not prove a cause.
10. **Read only.** Query Analyzer never ends a session, clears a cache, starts a trace, fails over or changes a setting. It can say who might, and what the risk is.

### How an entry becomes a finding

| ADV-01 field | Label in an entry |
| --- | --- |
| Rule ID | DG number (proposed) |
| Observed facts, scope and metrics | Evidence |
| Interpretation | Usually means |
| Confidence | Lower for each item under "Also consider" that is not ruled out |
| Next test | Check next |
| Risk | If confirmed |
| Suppressed claims | Do not conclude |

## Where to start

### The server is slow now

1. Find out whether one query, one application or everything is slow. Microsoft checks the application, Windows and the network before SQL Server [BLK-01](sources.md#blk-01).
2. List running requests, their waits and blockers, twice.
3. If there is blocking, go to the head of the chain ([DG-16](sql-server.md#dg-16-a-blocking-chain)).
4. If not, compare elapsed time with processor time. When elapsed time is much higher, the query is waiting [WAIT-29](sources.md#wait-29). A parallel query can hide this.
5. If it is waiting, follow the largest wait to its entry in [SQL Server symptoms](sql-server.md).
6. If it is using the processor, read its plan ([Plans and rewrites](rewrite-checks.md)). Some slow queries record almost no waits [WAIT-30](sources.md#wait-30).
7. If SQL Server is fast and the user still waits, go to [Hosts and applications](host-and-application.md).

### One query is slow

Start with [Reading a plan](rewrite-checks.md#reading-a-plan). Check first that you have the plan the application used ([DG-50](host-and-application.md#dg-50-fast-in-ssms-slow-in-the-application)).

### There was an outage or a failover

Save the evidence before anything else. Follow [Order of work after a failover](availability.md#order-of-work-after-a-failover).

## Numbers that sources disagree on

Use these as context. No row is an approved threshold for the product.

| Measurement | Value | Source |
| --- | --- | --- |
| Data file latency | Sustained 10–15 ms | Microsoft [RES-01](sources.md#res-01) |
| | 20 ms, but a baseline matters more | Tim Radney, 2015 [RES-09](sources.md#res-09) |
| | 20–25 ms for a whole drive | Glenn Berry, 2016 [RES-10](sources.md#res-10) |
| | Alert only above 200 ms for reads, 100 ms for writes | `sp_Blitz` [RES-11](sources.md#res-11) |
| Log write latency | 1 ms or less, for demanding systems | Microsoft customer team, quoted by Brent Ozar's company [RES-12](sources.md#res-12) |
| Memory limit | 75 percent of memory that other processes do not use | Microsoft [RES-32](sources.md#res-32) |
| | Keep back 1 GB, plus 1 GB per 4 GB from 4 to 16 GB, plus 1 GB per 8 GB above 16 GB | Jonathan Kehayias, 2012 [RES-33](sources.md#res-33) |
| Page life expectancy | The server's own baseline | Paul Randal, 2014 [RES-28](sources.md#res-28) |
| | Data cache in GB ÷ 4 × 300 seconds, called somewhat arbitrary | Jonathan Kehayias, passed on by Paul Randal [RES-28](sources.md#res-28) |
| | No warning. Watch waits instead | Brent Ozar, 2020 [RES-31](sources.md#res-31) |
| MAXDOP | 8 on a server with a single NUMA node and more than eight logical processors | Microsoft [WAIT-19](sources.md#wait-19) |
| Processor ready time, per virtual processor | Warning at 5 percent, critical at 10 | Jonathan Kehayias, 2012 [VM-04](sources.md#vm-04) |
| | 10 percent | Duncan Epping [VM-08](sources.md#vm-08) |
| Virtual to real processors | 1 to 1 with physical cores, as a start | VMware, 2026 [VM-14](sources.md#vm-14) |
| | 2 to 1 is supported with testing | VMware, 2026 [VM-15](sources.md#vm-15) |
| | Problems often start at 2 to 2.5 | Jonathan Kehayias, 2012 [VM-07](sources.md#vm-07) |
| Missed cluster heartbeats | 5 on Windows Server 2012 R2. 10 in one subnet and 20 across subnets on 2016 | Microsoft [HA-19](sources.md#ha-19) |
| | 10 across subnets on 2016. 20 for both on 2019 | Microsoft, Azure page, see the note in [HA-19](sources.md#ha-19) |
| | 40 recommended on Azure virtual machines | Microsoft [HA-21](sources.md#ha-21) |
| Failovers allowed before automatic failover stops | One fewer than the number of nodes, in 6 hours | Microsoft [HA-24](sources.md#ha-24) |
| | 3 in 6 hours, and 15 minutes on the same page | Microsoft [HA-25](sources.md#ha-25) |
| | 2 | Microsoft, Azure page [HA-21](sources.md#ha-21) |

## Sources used

### The ten requested authors

| Author | Claims | Used for | Keep in mind |
| --- | --- | --- | --- |
| Microsoft | 208 | Definitions, defaults, versions, permissions | Pages sometimes disagree with each other |
| Paul Randal | 22 | Wait types, latches, storage latency, log reuse | Many articles are from 2011 to 2014. The wait script was updated in November 2026 |
| Erik Darling | 14 | Parallelism, memory grants, reading plans | Some points come from summaries of videos |
| Brent Ozar and company | 13 | Common waits, `sp_Blitz` alert levels, TempDB | The scripts use alert levels, not health targets |
| Itzik Ben-Gan | 8 | `NULL`, joins, ties and window functions | Basis for much of the edge-case list |
| Pinal Dave | 6 | Measured wait examples on SQL Server 2025 | Two lab articles from October 2026 |
| Kimberly Tripp | 3 | Statistics and parameters, single-use plans, blocking alerts | Clearing the plan cache conflicts with this project's rules |
| Kalen Delaney | 2 | Cost of row versions | One article from 2014, read in part |
| Glenn Berry | 1 | One latency figure | Only one usable claim found |
| Adam Machanic | 1 | Blocking chains in `sp_WhoIsActive` | Read from the script. The documentation site has an expired certificate |

### Others we found

| Area | Authors |
| --- | --- |
| VMware and hosts | Deji Akomolafe (author of VMware's SQL Server guide), Jonathan Kehayias (SQLskills), Frank Denneman and Duncan Epping (Broadcom) |
| Application servers | Erland Sommarskog, Stephen Toub and David Fowler (Microsoft), Stephen Cleary, Joseph Pilov and Bob Dorr (Microsoft support), Vlad Mihalcea (Java) |
| Availability | Sean Gallardy, Allan Hirt, Anthony Nocentino, Elden Christensen (Microsoft) |
| Plans and T-SQL | Paul White, Hugo Kornelis, Aaron Bertrand, Grant Fritchey, Erin Stellato, Rob Farley |

The request asked for MVP names where we could find them. Two authors list the award on their own sites: [Erland Sommarskog](https://sommarskog.se/), first awarded in 2001, and [Jonathan Kehayias](https://www.sqlskills.com/about/jonathan-kehayias/), who is also a Microsoft Certified Master. The speaker page of [David Klee](https://sessionize.com/david-klee), a specialist in SQL Server on VMware, also lists it, but Klee's articles could not be opened. We did not check awards for anyone else.

### How the claims were checked

Claude agents did the research and the review. No person has reviewed the claims yet. A DBA can use the [review sheet](review.md).

1. Researchers recorded 375 claims from 245 pages.
2. A script opened each page again, where the site allowed it, and looked for the exact words quoted.
3. A different agent then read each claim beside its source and judged the wording, numbers, author and date.

| Result | Claims |
| --- | --- |
| Judged supported by the reviewer | 311 |
| Too strong or partly wrong, and corrected | 60 |
| Left out | 4 |

We reworded some supported claims for clarity, and added limits that the reviewer pointed out. The [source list](sources.md) shows every claim that passed. Entries without a code in brackets are general practice or our own reasoning. Have a DBA confirm those before they become product rules.

## Scope decisions

The project owner decided the first three on 22 December 2026. See the [decision record](../handoffs/2026-12-22-guide-decisions.md). The cards and planned days are unchanged.

| Topic | Status | What is still needed |
| --- | --- | --- |
| Edge-case list, and the rule for who chooses | Approved as a [starting list](rewrite-checks.md#starting-list-of-edge-cases) | Run each example on the test lab before it becomes required |
| Availability groups and clusters | Approved for after Phase 1, starting with files that an administrator supplies | Requirements, a phase and an estimate |
| Virtual machine and application evidence | Approved for after Phase 1, starting with files that an administrator supplies | Requirements, a phase and an estimate |
| A "what to ask for" list in findings | Proposed for R3, with ADV-01 | A decision |

Expert scripts such as `sp_WhoIsActive` and the First Responder Kit have their own licences. We used them to learn what to check. Do not copy their code without a licence review.

## What is still unconfirmed

- **The examples have not been run.** Neither the edge cases nor any query was tried on a server.
- **Three Broadcom articles on ready time** need a sign-in. Their thresholds are left out.
- **The cost of collecting locks with `sp_WhoIsActive`** is not confirmed, because its documentation site has an expired certificate.
- **Isolation level after a pooled connection is reused:** Sources conflict and are old. Show the current value of a session and claim nothing about where it came from.
- **`ANSI_NULLS`:** Microsoft pages conflict. [One](https://learn.microsoft.com/en-us/sql/t-sql/statements/set-ansi-nulls-transact-sql) says that it is always on from SQL Server 2017. Another still lists "off" as a limitation in SQL Server 2025 [PLAN-16](sources.md#plan-16). Read the actual setting.
- **Order of test runs and data volume:** We found no source to cite for alternating A and B. TST-02 already requires it.
- **How often to check an availability group:** The Microsoft page on this gives no safe interval.
- **Decimal places, `COALESCE` with a subquery and `ANSI_NULLS`** are the examples most in need of a real test.
