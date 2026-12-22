# SQL Server symptoms

Part of the [diagnostic guide](README.md). Read its [rules for every finding](README.md#rules-for-every-finding) first. Codes in brackets link to the [source list](sources.md).

Entries use the same labels, so that each can become a rule for ADV-01. **Check next** contains only read-only steps. **If confirmed** is advice for a person. Query Analyzer never carries it out.

## Contents

| Area | Entries |
| --- | --- |
| [Processor and parallelism](#processor-and-parallelism) | DG-01 to DG-03 |
| [Memory](#memory) | DG-04 to DG-08 |
| [Storage and transaction log](#storage-and-transaction-log) | DG-09 to DG-13 |
| [TempDB](#tempdb) | DG-14 and DG-15 |
| [Blocking and deadlocks](#blocking-and-deadlocks) | DG-16 to DG-23 |
| [Waits that point somewhere else](#waits-that-point-somewhere-else) | DG-24 |

`ASYNC_NETWORK_IO`, command timeouts and connection problems start in the application. They are in [Hosts and applications](host-and-application.md).

## Processor and parallelism

### DG-01 High processor use or SOS_SCHEDULER_YIELD

- **Evidence:** Change in `sys.dm_os_wait_stats`, runnable requests, and processor time per query. This wait does not appear in `sys.dm_os_waiting_tasks` [WAIT-25](sources.md#wait-25).
- **Usually means:** A thread used its full 4 ms turn and stepped aside [WAIT-23](sources.md#wait-23). Large or repeated scans of data already in memory are a common cause [WAIT-26](sources.md#wait-26).
- **Often misread as:** Proof that the server needs more processors. In one lab a query yielded 398 times and waited 3 ms in total [WAIT-53](sources.md#wait-53).
- **Also consider:** Another process using the processor [WAIT-28](sources.md#wait-28), or a virtual machine that is not getting time on its host, which can raise the count of this wait sharply [VM-47](sources.md#vm-47), [VM-48](sources.md#vm-48).
- **Check next:** Average signal wait, which is the time spent queuing for a processor. Paul Randal reads about 0.2 ms or less as a sign that processor pressure is not the problem [WAIT-24](sources.md#wait-24). Erik Darling looks at whether the wait stays at the top of the list with a total near or above uptime [WAIT-27](sources.md#wait-27). Then list the queries that use the most processor time.
- **Do not conclude:** Processor shortage from the rank of this wait alone.
- **If confirmed:** Tune the heaviest queries first. An index can cut reads but adds work to every write. More processors can raise licence cost.
- **Serves:** DBA-01, DBA-03.

### DG-02 Parallelism waits: CXPACKET, CXCONSUMER and CXSYNC

- **Evidence:** Change in wait stats, and rows per thread in an actual plan. The names depend on version. `CXCONSUMER` was split out in 2016 SP2 and 2017 CU3 [WAIT-14](sources.md#wait-14), and the `CXSYNC` waits in 2022 [WAIT-15](sources.md#wait-15).
- **Usually means:** Threads in a parallel query are waiting for each other. That is normal in a healthy parallel plan.
- **Often misread as:** A reason to set MAXDOP to 1 for the whole server. Aaron Bertrand calls that the classic knee-jerk reaction [WAIT-18](sources.md#wait-18).
- **Also consider:** Uneven work between threads, which wrong row estimates can cause [PLAN-10](sources.md#plan-10), or a cost threshold still at its default of 5, which Microsoft calls a starting point and not a recommendation [WAIT-20](sources.md#wait-20).
- **Check next:** Rows per thread in a saved actual plan, if there is one. Do not run the query to get one. Then the other waits on the same request, and the MAXDOP and cost threshold settings.
- **Do not conclude:** That `CXCONSUMER` is always harmless. Paul Randal normally filters it out but investigates long waits on it [WAIT-16](sources.md#wait-16). Erik Darling shows it hiding badly skewed work [WAIT-17](sources.md#wait-17). `sp_BlitzFirst` keeps it [WAIT-11](sources.md#wait-11). Plan wait statistics leave it out, along with lock waits [WAIT-12](sources.md#wait-12).
- **Do not show:** Wait time as a percentage of the query. Waits add up across threads and can exceed elapsed time [WAIT-52](sources.md#wait-52).
- **If confirmed:** Fix the query and its estimates before server settings. A server-wide change can slow reporting queries.
- **Serves:** DBA-01, DBA-03, PLN-04.

### DG-03 THREADPOOL: no worker threads left

- **Evidence:** Waiting tasks now, and change in wait stats. New logins may fail. An administrator can use the dedicated admin connection, which allows one session and is sysadmin only [BLK-20](sources.md#blk-20).
- **Usually means:** Requests are running much longer than usual, for example because they are blocked, and hold every worker [WAIT-31](sources.md#wait-31).
- **Often misread as:** A setting that is too low. Microsoft says that it most commonly means unusually long batches, and not only a low setting [WAIT-31](sources.md#wait-31).
- **Also consider:** A blocking chain, many parallel queries, or a flood of connections.
- **Check next:** Look for a blocking chain first (DG-16). Erik Darling treats a total of 5 to 10 percent of uptime or more as a sign of a consistent problem [WAIT-33](sources.md#wait-33).
- **Do not conclude:** That nothing was wrong because history is empty. Query Store records waits during execution only [WAIT-07](sources.md#wait-07).
- **If confirmed:** Remove the cause of the long requests. Raising the limit can hide it.
- **Serves:** DBA-01, DBA-03.

## Memory

### DG-04 RESOURCE_SEMAPHORE: queries waiting for memory

- **Evidence:** `sys.dm_exec_query_memory_grants`, which lists current requests only [RES-21](sources.md#res-21), and `sys.dm_exec_query_resource_semaphores`. Error 8645 means a request waited too long for its grant [RES-23](sources.md#res-23).
- **Usually means:** Running queries hold so much workspace memory that others cannot start [WAIT-43](sources.md#wait-43).
- **Often misread as:** A server that needs more memory.
- **Also consider:** Wrong row estimates, wide columns in sorts, a burst of similar queries, or a low memory limit. By default one query may take 25 percent of the memory available for grants [RES-20](sources.md#res-20).
- **Check next:** Requested, granted, used and ideal memory for each request. The ideal figure depends on the row estimate, so it can be wrong too [RES-22](sources.md#res-22).
- **Do not conclude:** That no queue means no pressure. Large grants can push pages out of the data cache and raise disk reads without this wait ever appearing [RES-27](sources.md#res-27).
- **If confirmed:** Correct the estimates, indexes or query. A hint that caps the grant can cause spills to TempDB.
- **Serves:** DBA-01.

### DG-05 Grants that are too large or too small, and spills

- **Evidence:** Granted and used memory, and spill warnings, in an actual plan.
- **Usually means:** The estimate of the number or size of rows was wrong. One demonstration was granted 9.4 GB and used 380 MB [RES-26](sources.md#res-26).
- **Often misread as:** A serious fault whenever any spill appears.
- **Also consider:** Parameter values that need different grants, or memory grant feedback that is still adjusting. Feedback recalculates when a grant is more than twice what was used [RES-24](sources.md#res-24). Keeping it across restarts needs Query Store in read-write mode on SQL Server 2022 [RES-25](sources.md#res-25).
- **Check next:** In saved actual plans, the size and time of the spill, not just its presence. Compare past executions. Do not run the query again.
- **Do not conclude:** A permanent problem from one execution.
- **Serves:** PLN-03, PLN-04, TST-04.

### DG-06 Low page life expectancy

- **Evidence:** The Buffer Manager counter, and the Buffer Node counter for each NUMA node. The overall figure can hide one node under pressure [RES-29](sources.md#res-29).
- **Usually means:** Pages are leaving the data cache quickly. A sudden drop, or a lasting fall below the server's own baseline, is what matters.
- **Often misread as:** A fault below 300 seconds. Paul Randal calls 300 far too low for modern servers and prefers the server's own baseline [RES-28](sources.md#res-28).
- **Also consider:** A recent restart, because the value rises by only one each second [RES-30](sources.md#res-30), a large memory grant, index maintenance or an integrity check.
- **Check next:** Changes in `PAGEIOLATCH` and `RESOURCE_SEMAPHORE` waits over the same period.
- **Do not conclude:** Memory shortage from this number alone. Brent Ozar removed the warning from `sp_BlitzFirst` and relies on waits instead [RES-31](sources.md#res-31).
- **Proposal:** Do not build a rule on this counter. Show it only as context.
- **Serves:** DBA-03.

### DG-07 Memory taken by something else

- **Evidence:** `sys.dm_os_process_memory`, `sys.dm_os_sys_memory`, the memory limit, and the "paged out" message in the error log. That message appears when less than half of the committed memory is in physical memory [RES-34](sources.md#res-34).
- **Usually means:** Windows, another process or the virtual machine host is competing for memory.
- **Often misread as:** A leak in SQL Server. Using memory up to its limit is normal.
- **Check next:** Memory limit, largest memory clerks and other instances on the server. Ask the virtualization administrator about ballooning ([DG-44](host-and-application.md#dg-44-memory-reclaimed-by-the-host)).
- **Do not conclude:** Which process took the memory. SQL Server views do not list other processes.
- **If confirmed:** Set a memory limit. Starting points differ, see [the threshold table](README.md#numbers-that-sources-disagree-on). Locking pages in memory protects only part of what SQL Server uses [RES-35](sources.md#res-35), and it can starve Windows if the limit is too high.
- **Serves:** DBA-03.

### DG-08 Plan cache full of single-use plans

- **Evidence:** `sys.dm_exec_cached_plans` by type and use count.
- **Usually means:** The application sends values as text instead of parameters.
- **Often misread as:** A problem because of its size. Without memory pressure, unused plans simply stay in the cache [RES-45](sources.md#res-45).
- **Check next:** Compile rate, and whether the data cache is short of memory at the same time.
- **Do not conclude:** Waste from a matching query hash alone (CAC-03).
- **If confirmed:** Parameterize in the application. "Optimize for ad hoc workloads" means single-use plans can no longer be viewed [RES-44](sources.md#res-44). Forced parameterization can produce worse plans [RES-46](sources.md#res-46).
- **Never:** Clear the cache. In a 2010 post, Kimberly Tripp recommended clearing all ad hoc and prepared plans to remove the single-use ones [RES-47](sources.md#res-47). This project does not allow clearing a shared cache.
- **Serves:** CAC-01 to CAC-04.

## Storage and transaction log

### DG-09 PAGEIOLATCH waits and slow data files

- **Evidence:** Change in `sys.dm_io_virtual_file_stats` for each file, with the number of reads beside the latency. The counters start again when SQL Server restarts [RES-05](sources.md#res-05).
- **Usually means:** Queries are waiting for pages to be read. SQL Server is often reading more than before, for example after a lost index, a changed plan or memory pressure [WAIT-34](sources.md#wait-34), [RES-08](sources.md#res-08).
- **Often misread as:** Slow storage. The access pattern matters too. In one lab, 3,000 scattered reads waited 457 ms and a cold scan of the whole table waited 7 ms [WAIT-54](sources.md#wait-54).
- **Also consider:** Backups or integrity checks in the same period, shared storage, the virtual machine layer, or a filter driver such as antivirus. If Windows shows low latency and SQL Server shows high latency, the delay is between them [RES-03](sources.md#res-03).
- **Check next:** Compare both the count and the average duration with a baseline [WAIT-35](sources.md#wait-35). Then list the queries that read the most.
- **Do not conclude:** Where in the path the delay is. Show no latency when there was no I/O.
- **If confirmed:** Reduce reads first, then look at memory, then storage.
- **Thresholds:** Sources range from 10 to 200 ms because they serve different purposes. See [the table](README.md#numbers-that-sources-disagree-on).
- **Serves:** DBA-03.

### DG-10 WRITELOG and slow log writes

- **Evidence:** Change in the wait, and write latency of the log file.
- **Usually means:** Sessions are waiting for the log to be written. Microsoft names log disk latency as the most common cause [RES-14](sources.md#res-14).
- **Often misread as:** A reason to buy faster disks at once. Brent Ozar advises finding the queries that write most first [WAIT-37](sources.md#wait-37).
- **Also consider:** Many very small transactions. In one lab, 5,000 single-row commits caused 5,000 waits, and the same rows in one transaction caused one [WAIT-51](sources.md#wait-51).
- **Check next:** Average duration per wait and file latency. A faster disk can raise the number of waits, because more work gets through [RES-15](sources.md#res-15). In an availability group, look at `HADR_SYNC_COMMIT` separately ([DG-34](availability.md#dg-34-hadr_sync_commit-commits-waiting-for-a-secondary)).
- **Do not conclude:** Anything from the wait count alone.
- **If confirmed:** Group small commits, remove unneeded indexes or move the log. Delayed durability can lose committed data.
- **Serves:** DBA-03.

### DG-11 Error 833: I/O took longer than 15 seconds

- **Evidence:** The SQL Server error log.
- **Usually means:** A read or write stalled in the I/O path [RES-04](sources.md#res-04).
- **Often misread as:** A bad query.
- **Also consider:** Overloaded storage, firmware, drivers, antivirus, or a virtual machine paused by a snapshot.
- **Check next:** Match the times against storage, backup and host logs. Someone else holds those ([who to ask](host-and-application.md#what-to-ask-for)).
- **Do not conclude:** Which layer stalled.
- **Serves:** DBA-03.

### DG-12 File growth and log fragments

- **Evidence:** Growth settings, `sys.dm_db_log_info`, and whether instant file initialization is on.
- **Usually means:** Files grew in many small steps. Too many virtual log files slow startup and restore.
- **Often misread as:** A fault above 100 virtual log files. That number is only a filter in a Microsoft example query [RES-17](sources.md#res-17).
- **Version matters:** From SQL Server 2022, log growth of up to 64 MB creates one virtual log file [RES-16](sources.md#res-16) and can use instant initialization [RES-18](sources.md#res-18).
- **If confirmed:** Set file sizes in advance. Shrinking and growing the log needs a planned window.
- **Serves:** DBA-03.

### DG-13 The transaction log keeps growing

- **Evidence:** `log_reuse_wait_desc` in `sys.databases`, and the oldest open transaction.
- **Usually means:** Something is stopping log space from being reused, such as a long transaction, a missing log backup or a secondary replica that is behind.
- **Often misread as:** The current cause. The column shows the reason at the last attempt, which may have passed [BLK-51](sources.md#blk-51).
- **Also consider:** A suspended availability group database, which delays clearing of the log on the primary [HA-30](sources.md#ha-30). With accelerated database recovery, check the persistent version store as well. It is in the data files and not in the log. It can grow because of long transactions and long reads [BLK-54](sources.md#blk-54).
- **Do not suggest:** Shrinking the log or changing the recovery model as a fix.
- **Serves:** DBA-02, DBA-03.

## TempDB

### DG-14 PAGELATCH waits: contention on pages in memory

- **Evidence:** The waiting resource. Database 2 is TempDB. Use the page type to separate allocation pages from system table pages.
- **Usually means:** Many threads want the same page in memory [WAIT-38](sources.md#wait-38). In TempDB it can be an allocation page [RES-40](sources.md#res-40). In a user table it is often the last page of an index that grows at one end [WAIT-38](sources.md#wait-38).
- **Often misread as:** A disk problem. The similar name `PAGEIOLATCH` means a disk read. `PAGELATCH` does not.
- **Also consider:** The version. SQL Server 2019 and 2022 reduced allocation contention [WAIT-41](sources.md#wait-41), [RES-38](sources.md#res-38), so older advice may not apply.
- **Check next:** Number and size of TempDB data files. Microsoft suggests one per processor up to eight, then four more at a time if contention continues [RES-36](sources.md#res-36), all the same size [RES-37](sources.md#res-37).
- **Do not conclude:** That the file count is wrong when there is no contention. Latch waits matter when they stop throughput from growing while processors are free [WAIT-39](sources.md#wait-39).
- **If confirmed:** More files help allocation pages only. Memory-optimized metadata suits contention on system tables. It needs a restart and has limits [RES-39](sources.md#res-39).
- **Serves:** DBA-03.

### DG-15 TempDB is filling up

- **Evidence:** `sys.dm_db_file_space_usage`, split into user objects, internal objects, version store and free space.
- **Usually means:** Large sorts or joins spilling, large temporary tables, or old row versions that cannot be removed.
- **Often misread as:** The fault of the session using the most space. One open transaction in any database can stop version cleanup for all of them [RES-43](sources.md#res-43).
- **Check next:** Add running tasks to the session figures, because session counters update only when a task ends [RES-42](sources.md#res-42). Check version store space by database [RES-41](sources.md#res-41).
- **Do not conclude:** That a session should be ended.
- **Version matters:** With accelerated database recovery, row versions are kept in the user database [BLK-45](sources.md#blk-45).
- **Serves:** DBA-03.

## Blocking and deadlocks

### DG-16 A blocking chain

- **Evidence:** `sys.dm_exec_requests`, `sys.dm_exec_sessions` and `sys.dm_os_waiting_tasks`, sampled more than once. One sample cannot show whether blocking continues [BLK-12](sources.md#blk-12).
- **Usually means:** One session at the head of the chain holds locks that others need. Sort by the number of sessions blocked all the way down the chain, as `sp_WhoIsActive` can [BLK-04](sources.md#blk-04).
- **Often misread as:** The fault of the longest-waiting query. That is a victim.
- **Check next:** Find out why the head of the chain still holds its locks. It may be running, waiting on something else, idle in a transaction (DG-17) or rolling back (DG-23).
- **Do not conclude:** That there is no blocker because the blocking ID is empty or 0. The blocker may be impossible to identify [BLK-14](sources.md#blk-14).
- **Special IDs:** −2 is an orphaned distributed transaction [BLK-15](sources.md#blk-15). −3 is a deferred recovery transaction [BLK-16](sources.md#blk-16). −4 is a latch owner that could not be determined [BLK-17](sources.md#blk-17). −5 is a latch with no tracked owner, and is not a problem by itself [BLK-18](sources.md#blk-18). Show each with its meaning and never as a session ID. For −4 and −5, say that the owner is unknown.
- **Serves:** DBA-02.

### DG-17 An idle session at the head of the chain

- **Evidence:** `sys.dm_exec_sessions` with an open transaction. `sys.dm_exec_requests` does not list idle sessions [BLK-10](sources.md#blk-10).
- **Usually means:** The application started a transaction and did not finish it. A timeout or cancel ends the query but leaves the transaction open, with its locks, unless `XACT_ABORT` is on [BLK-08](sources.md#blk-08), [BLK-09](sources.md#blk-09).
- **Often misread as:** The last statement's fault. The last batch is history. It may not be the one that took the locks.
- **Also consider:** Implicit transactions, where even a SELECT can start a transaction [BLK-21](sources.md#blk-21).
- **Check next:** Start time of the transaction, log used, program, host and login. Then ask the application team about timeouts and rollback.
- **Do not conclude:** That the session is abandoned or safe to end.
- **If confirmed:** The client should roll back after any error, including a timeout [BLK-24](sources.md#blk-24). `XACT_ABORT ON` helps, but it changes what happens after an error.
- **Serves:** DBA-02.

### DG-18 Blocking that has already ended

- **Evidence:** Blocked process reports, if someone turned them on. By default there are none [BLK-31](sources.md#blk-31). The built-in `system_health` session records lock waits longer than 30 seconds [BLK-32](sources.md#blk-32).
- **Often misread as:** Proof that nothing was blocked.
- **Check next:** Show the oldest event still held, because `system_health` keeps a number of files and not a number of days [BLK-33](sources.md#blk-33).
- **Ask the administrator:** To turn on blocked process reports. Query Analyzer never changes this setting.
- **Serves:** DBA-02, DBA-05.

### DG-19 Lock escalation

- **Evidence:** A shared or exclusive lock on a whole table in `sys.dm_tran_locks`.
- **Usually means:** One statement took at least 5,000 locks on one table or index [BLK-26](sources.md#blk-26), or locks used too much memory [BLK-27](sources.md#blk-27).
- **Often misread as:** The cause of every table lock. Hints and schema changes take them too.
- **Do not conclude:** Escalation from a row count alone.
- **If confirmed:** Use smaller batches, better indexes or shorter transactions.
- **Serves:** DBA-02.

### DG-20 Schema locks

- **Evidence:** `LCK_M_SCH_S` or `LCK_M_SCH_M` waits.
- **Usually means:** A schema change is waiting for a running query, and later queries wait behind it. Adding a foreign key locks every table involved [BLK-30](sources.md#blk-30).
- **Often misread as:** Ordinary blocking that `NOLOCK` avoids.
- **Check next:** The oldest request for a schema change, and what is ahead of it.
- **Serves:** DBA-02.

### DG-21 Deadlocks

- **Evidence:** Saved deadlock graphs and the `system_health` files.
- **Usually means:** Two sessions took locks in opposite order.
- **Often misread as:** The victim's fault. SQL Server chooses the lowest priority, then the cheapest to roll back [BLK-36](sources.md#blk-36).
- **Also consider:** Foreign key checks, which can block even when readers use row versions [BLK-40](sources.md#blk-40), and schema changes [BLK-30](sources.md#blk-30).
- **Check next:** Statements, lock types and isolation level of each process. Gail Shaw finds the isolation level and the statement that completed the deadlock the most useful [BLK-39](sources.md#blk-39).
- **Do not conclude:** That there were no deadlocks. A query on the in-memory buffer returns only about 4 MB [BLK-34](sources.md#blk-34), old files are overwritten [BLK-33](sources.md#blk-33), and SQL Server cannot detect a deadlock that runs through the client [BLK-13](sources.md#blk-13).
- **If confirmed:** Take locks in one order, shorten transactions and add supporting indexes. The application should pause briefly before it retries [BLK-37](sources.md#blk-37). A retry must be safe to repeat, and it hides the cause.
- **Serves:** DBA-05.

### DG-22 Isolation level and wrong results

- **Evidence:** Isolation level of the session, database options and table hints.
- **Usually means:** The query can return wrong rows under load even though it works in a test.
- **What each level allows:**
  - `NOLOCK` can return uncommitted, repeated or missing rows [PLAN-30](sources.md#plan-30).
  - Default read committed with locks can return a row twice or miss it while keys change [BLK-41](sources.md#blk-41).
  - Read committed snapshot can change application behaviour that relied on blocking [BLK-47](sources.md#blk-47).
  - Snapshot can fail an update with error 3960 [BLK-44](sources.md#blk-44).
- **Version matters:** Optimized locking exists from SQL Server 2025 and is off by default there [BLK-48](sources.md#blk-48). At the default isolation level it replaces many row locks with one [BLK-49](sources.md#blk-49), and part of it can change results [BLK-50](sources.md#blk-50). Check whether it is on before applying any rule that counts locks.
- **Do not suggest:** `NOLOCK`, or read committed snapshot as a safe switch. Row versions use extra space [BLK-45](sources.md#blk-45) and add work to updates [BLK-60](sources.md#blk-60).
- **Serves:** DBA-02, DEV-02, TST-02.

### DG-23 A rollback that takes a long time

- **Evidence:** The session status, log used, and whether accelerated database recovery is on.
- **Usually means:** SQL Server is undoing work. Without accelerated recovery, this is often no faster than doing it [BLK-56](sources.md#blk-56). With it, rollback is usually almost instant [BLK-53](sources.md#blk-53).
- **Often misread as:** Something a restart will fix. The database stays unavailable until recovery finishes the open transactions [BLK-57](sources.md#blk-57).
- **Do not suggest:** `KILL` or a restart. Show how much work would be lost and leave the choice to the administrator.
- **Serves:** DBA-02.

## Waits that point somewhere else

### DG-24 OLEDB, PREEMPTIVE and backup waits

- **`OLEDB`:** Linked servers cause it, but so do monitoring tools that query system views, and `DBCC CHECKDB` [WAIT-47](sources.md#wait-47). Check monitoring first.
- **`PREEMPTIVE_OS_WRITEFILEGATHER`:** Files are being filled with zeros, often during growth [WAIT-42](sources.md#wait-42). See DG-12.
- **Backup waits:** These usually come from the backup itself. Compare them with the backup schedule before acting. This point is general practice and has no source here.
- **Waits high by count only:** Rank by total time first. In one lab a wait occurred 119,175 times and cost 95 ms [WAIT-53](sources.md#wait-53).
- **Serves:** DBA-03.

## Permissions and versions

Test the read path and report what is missing. A user without permission may see only their own session [BLK-19](sources.md#blk-19).

| Views | Up to 2019 | 2022 and later |
| --- | --- | --- |
| File statistics. Most other performance views are similar, but confirm each one | `VIEW SERVER STATE` | `VIEW SERVER PERFORMANCE STATE` [RES-06](sources.md#res-06) |
| `sys.dm_server_services`, for instant file initialization | `VIEW SERVER STATE` | `VIEW SERVER SECURITY STATE` [RES-19](sources.md#res-19) |
| `sys.master_files` | Needs a separate right. A tool can silently get fewer rows [RES-07](sources.md#res-07) | Same |

Check these before choosing a rule: version, compatibility level, accelerated database recovery, read committed snapshot, optimized locking, and start time of the instance.
