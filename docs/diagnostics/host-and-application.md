# Hosts and applications

Part of the [diagnostic guide](README.md). Read its [rules for every finding](README.md#rules-for-every-finding) first. Codes in brackets link to the [source list](sources.md).

A SQL Server connection cannot see the virtual machine host or the inside of an application. In these entries Query Analyzer's job is to say what is missing, who has it and what to ask for. It should not report a cause.

**Virtual machine hosts and application servers are for after Phase 1.** The project owner approved them on 22 December 2026, starting with files that an administrator supplies. They have no requirement, phase or estimate yet. Until then, EXT-04 covers only asking for a missing application capture. See the [scope decisions](README.md#scope-decisions).

## Virtual machine hosts

SQL Server can report that it runs on a virtual machine, but not which product or how busy the host is [VM-43](sources.md#vm-43).

### DG-40 The virtual machine waits for a processor (CPU ready time)

- **Evidence:** Ready time from vCenter or `esxtop`. Only the virtualization administrator has it.
- **Usually means:** Too many virtual processors are competing for the host's real ones.
- **Why it matters here:** SQL Server counts this time as part of its own waits, so a resource can look slower than it is [VM-46](sources.md#vm-46). In one lab, raising ready time from about 1 to 5 and then 28 percent raised `SOS_SCHEDULER_YIELD` waits from 1,392 to 2,514 and then 10,455 [VM-48](sources.md#vm-48).
- **Read the number correctly:** vCenter shows milliseconds and `esxtop` shows a percentage [VM-01](sources.md#vm-01).

  `ready % = milliseconds ÷ (interval in seconds × 1,000) × 100`

  The live chart uses 20 seconds, so 1,000 ms is 5 percent [VM-02](sources.md#vm-02). The figure for a whole virtual machine adds up all its processors. Divide it by their number [VM-03](sources.md#vm-03).
- **Also consider:** A processor limit set on the virtual machine, which causes ready time even on a quiet host [VM-05](sources.md#vm-05), [VM-10](sources.md#vm-10).
- **Do not conclude:** That adding virtual processors will help. It often makes this worse [VM-06](sources.md#vm-06).
- **Thresholds:** They differ by author. See [the table](README.md#numbers-that-sources-disagree-on).

### DG-41 Short freezes of the whole machine

- **Evidence:** Gaps in the error log, I/O freeze messages, a failover, or many sessions slow at the same moment. Compare these with migration, snapshot and backup times from the host.
- **Usually means:** The virtual machine was paused. Creating or removing a snapshot on a busy server can take a long time and slow it down [VM-32](sources.md#vm-32). A backup that uses Windows snapshots also freezes database I/O until the snapshot is created [VM-34](sources.md#vm-34).
- **Often misread as:** A SQL Server fault.
- **Also consider:** Moving a virtual machine between hosts. VMware describes about one second of interruption. SQL Server and the Windows cluster have no built-in way to prepare for it [VM-35](sources.md#vm-35).
- **Do not conclude:** That a virtual machine backup clears the log. Log backups are still needed for that [VM-33](sources.md#vm-33).

### DG-42 Processor layout and settings

- **Evidence:** NUMA layout inside the machine, compared with the host layout.
- **What to ask:** Virtual processors, cores per socket, processor hot add, power policy, and the ratio of virtual to real processors on the host.
- **Version matters:** VMware's September 2026 guide says not to enable processor hot add for SQL Server 2025 [VM-16](sources.md#vm-16). Microsoft lists the feature as deprecated in that version [VM-17](sources.md#vm-17).
- **Do not conclude:** That the layout is wrong without seeing the host side.

### DG-43 Storage latency by layer

- **Evidence:** File latency from SQL Server (DG-09), and device and kernel latency from the host.
- **Read them together:** High device latency points to the storage array [VM-28](sources.md#vm-28). High kernel latency points to queuing inside the host [VM-29](sources.md#vm-29). High latency in SQL Server with low latency on the host points to the guest. That last reading is our inference.
- **Note:** The published device limit of 25 ms dates from spinning disks and is generous for flash [VM-28](sources.md#vm-28).

### DG-44 Memory reclaimed by the host

- **Evidence:** Balloon and swap figures from the host. SQL Server sees only the effects.
- **Usually means:** The host is short of memory, or a memory limit was left on the virtual machine. Limits are often inherited from a template [VM-24](sources.md#vm-24).
- **Often misread as:** SQL Server using too much memory. VMware says SQL Server's own views are more reliable than the host's memory counters for this [VM-25](sources.md#vm-25).
- **Also consider:** Memory swapped out by the host does not return by itself after the shortage ends [VM-23](sources.md#vm-23).
- **If confirmed:** A full reservation prevents both effects [VM-21](sources.md#vm-21).

### Other platforms

VMware numbers do not carry over.

| Platform | What to ask for |
| --- | --- |
| Hyper-V | `CPU Wait Time Per Dispatch`, in nanoseconds and not percent [VM-50](sources.md#vm-50) |
| Azure virtual machine | Percentage of the disk and machine limits used. Microsoft flags 95 percent or more for 5 minutes with latency above 500 ms [VM-51](sources.md#vm-51) |
| Amazon EC2 | The two "exceeded" checks for the EBS limits of the instance [VM-52](sources.md#vm-52) |

## Applications

### DG-50 Fast in SSMS, slow in the application

- **Evidence:** Plan attributes, compiled parameter values and SET options of both plans.
- **Usually means:** The two may be using different cached plans. SSMS turns `ARITHABORT` on and applications usually do not, and that setting separates cache entries [APP-04](sources.md#app-04), [PLAN-13](sources.md#plan-13).
- **Often misread as:** `ARITHABORT` making the query slow. Changing it in the application does not fix a plan that depends on parameter values [APP-06](sources.md#app-06).
- **Also consider:** Blocking that has since ended [APP-07](sources.md#app-07), string parameters sent without a length [APP-08](sources.md#app-08), a different default schema [APP-09](sources.md#app-09), or text sent as Unicode to a `varchar` column [APP-11](sources.md#app-11).
- **Check next:** Compare captured plans and times for the same statement, parameter values, types and settings. Do not run a statement that changes data to get them. A gap is a clue and not a diagnosis [WAIT-56](sources.md#wait-56).
- **Do not conclude:** Parameter sensitivity from a time difference alone.

### DG-51 ASYNC_NETWORK_IO: the client is not taking its results

- **Evidence:** The wait, with program, host and statement, sampled several times [APP-17](sources.md#app-17).
- **Usually means:** The application has stopped reading or reads rows slowly [APP-12](sources.md#app-12). It may also ask for more than it uses.
- **Often misread as:** A slow network. Paul Randal says it is rarely the network [WAIT-45](sources.md#wait-45).
- **Also consider:** A busy application server [APP-14](sources.md#app-14). The network is possible too. A network trace can show it, the wait alone cannot [APP-15](sources.md#app-15).
- **Why it matters:** SQL Server may keep locks while it waits, so a slow client can block others [APP-13](sources.md#app-13).
- **Check next:** Rows and columns returned, compared with what the application needs.

### DG-52 Command timeouts

- **Evidence:** An attention event right after the query ends, with a duration near the timeout [APP-30](sources.md#app-30).
- **Usually means:** The client gave up. The default is often 30 seconds [APP-35](sources.md#app-35).
- **Often misread as:** SQL Server ending the query, or a transaction that was rolled back. A transaction stays open unless the client rolls it back or `XACT_ABORT` is on [APP-31](sources.md#app-31). See DG-17.
- **Also consider:** A client that cancels because it has read enough rows [APP-32](sources.md#app-32).
- **If confirmed:** Fix the slow query or the blocking. A longer timeout can lengthen a blocking chain.

### DG-53 Connection and pool timeouts

- **Evidence:** The exact error text and pool counters from the application. The details below describe SqlClient for .NET. Other libraries differ.
- **Separate three cases:** The connection failed, no pooled connection became free, or the command timed out. Connection and command timeouts are separate limits [APP-35](sources.md#app-35). Waiting for a pooled connection counts against the connection timeout.
- **Often misread as:** A pool that is too small. A leak, slow queries, blocking or too many separate pools can cause the same error [APP-19](sources.md#app-19). Any difference in the connection string creates another pool [APP-20](sources.md#app-20).
- **Also consider:** An old error shown again. After a failure the pool can repeat it for 5 seconds, then for up to a minute [APP-21](sources.md#app-21).
- **Do not conclude:** A leak from many idle sessions. Pools keep idle connections on purpose.
- **Check next:** Ask for the count of reclaimed connections, which the application never closed [APP-22](sources.md#app-22).

### DG-54 Many small queries

- **Evidence:** Very high execution counts with a short time each.
- **Usually means:** The application runs one query per row. Lazy loading in data libraries easily causes this [APP-45](sources.md#app-45), [APP-46](sources.md#app-46).
- **Often misread as:** A healthy database, because each query is fast.
- **Example:** In one lab, reading 4,000 rows one at a time took 12 to 23 times as long as one query, with the client on the same machine [WAIT-55](sources.md#wait-55).
- **Do not conclude:** This pattern from execution count alone. Ask how many queries one user action sends.

### DG-55 The application server is short of threads

- **Evidence:** Thread count, queue length and processor use from the application server.
- **Usually means:** In a .NET application, code is blocking pool threads while it waits. The thread count climbs slowly while the processor stays well below full [APP-37](sources.md#app-37).
- **Also consider:** A full request queue in IIS, which returns error 503 [APP-42](sources.md#app-42).
- **Do not conclude:** A database problem because the page is slow. Compare the whole request time with the SQL time first.

### DG-56 Linking a query to an application

| Link | What it proves |
| --- | --- |
| Program and host name | A candidate. The client supplies the values [APP-47](sources.md#app-47), and different applications often share a default name [APP-48](sources.md#app-48) |
| Query tag or comment | A place in the code, not one request [APP-51](sources.md#app-51) |
| Trace ID in `CONTEXT_INFO` | Written for text commands only. It can be wrong for stored procedures and with MARS [APP-50](sources.md#app-50), and an idle pooled session can still show the old value [APP-24](sources.md#app-24) |
| Same time | A candidate. Clocks must be synchronized first. Windows promises 1 second or better only when it is set up for it [APP-52](sources.md#app-52) |

## What to ask for

Send one request with the same start time, end time and time zone for everyone. Ask for the problem period and a normal period of the same length.

### From the virtualization administrator

- Ready time, co-stop and processor limit for each virtual processor.
- Balloon, swap, reservation and memory limit.
- Latency for each virtual disk and datastore, split into device and kernel time.
- Times of migrations, snapshots, backups and host restarts.
- Host processor layout, power policy, and virtual processors in use against real ones.

Ask for the 20-second data soon after the problem, and for the interval used. Longer charts are averaged and lose detail [VM-54](sources.md#vm-54).

### From the application team

- Exact error text, time, server and process.
- Command timeout, connection timeout, pool limits and driver version, without passwords or full connection strings.
- How the code starts, ends and rolls back transactions, and its retry policy.
- One trace of a slow request that shows every query it sent.
- Thread, memory and pool counters for the period, and restart times.

### From the server, cluster or storage administrator

- Cluster log with its time zone, and Windows System and Application event logs.
- Heartbeat, lease, health check and failure limit settings as they are now.
- Disk latency at Windows level, installed filter drivers, and antivirus exclusions.
- Storage events and backup schedules for the period.
