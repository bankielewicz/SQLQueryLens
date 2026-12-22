# Availability groups and clusters

Part of the [diagnostic guide](README.md). Read its [rules for every finding](README.md#rules-for-every-finding) first. Codes in brackets link to the [source list](sources.md).

**This topic is for after Phase 1.** The project owner approved it on 22 December 2026, starting with files that an administrator supplies. It has no requirement, phase or estimate yet. See the [scope decisions](README.md#scope-decisions).

Most of the evidence for an outage is outside SQL Server, and the server may be down. Query Analyzer should accept saved files and name the missing ones, not promise a cause.

## Order of work after a failover

1. **Save the evidence first.** Logs are kept by size or number of files, not by age.

   | Evidence | Default limit |
   | --- | --- |
   | SQL Server error log | Six old files. Every restart starts a new one [HA-05](sources.md#ha-05) |
   | `system_health` | 5 MB × 4 files, or 100 MB × 10 on Standard and Enterprise [HA-06](sources.md#ha-06) |
   | Diagnostic files of a failover cluster instance (`SQLDIAG`) | 100 MB × 10 files [HA-07](sources.md#ha-07) |

2. **Agree on the clock.** Record the time zone of every file. The cluster log uses GMT unless it was created with `-UseLocalTime` [HA-04](sources.md#ha-04). SQL Server text inside that log can be in local time, so one file can mix two clocks. The SQL Server error log uses local time, and Extended Events timestamps are stored in UTC, although some time fields inside the events can be local [HA-03](sources.md#ha-03).
3. **Find out which node was primary at the time.** The cluster log from that node is the best source for the type of failure [HA-01](sources.md#ha-01).
4. **Collect in this order:** replica state, error logs from the old and new primary, `AlwaysOn_health` files from every replica, cluster log, Windows event logs, then host and backup records.
5. **Name the type of failure, then look for its cause.** Microsoft lists a Windows cluster event, such as loss of a node or of quorum, and four SQL Server health events: service not running, lease timeout, health check timeout and internal health [HA-09](sources.md#ha-09). A manual failover is separate.

`AlwaysOn_health` events do not include the server name by default [HA-08](sources.md#ha-08). Label each file with its replica before merging them.

## Entries

### DG-30 Failover after a lease timeout

- **Evidence:** Error 19407 and the cluster log.
- **Usually means:** SQL Server or the cluster process could not run in time. High processor use, low memory, a memory dump or loss of quorum can cause it, even if the group had no other fault [HA-10](sources.md#ha-10).
- **Often misread as:** A SQL Server crash or a network failure.
- **Also consider:** A paused virtual machine, from a slow migration [HA-14](sources.md#ha-14) or a host-level backup [HA-15](sources.md#ha-15).
- **Check next:** The performance figures logged with the timeout, then migration, snapshot and backup times from the virtualization administrator.
- **Do not conclude:** That the server was healthy because its own processor figures look normal. This is our inference.
- **If confirmed:** Fix the pause first. Longer timeouts are a mitigation, and they also delay a real failover.

### DG-31 Failover after a health check timeout or an internal health error

- **Evidence:** Cluster log and `system_health`.
- **Usually means:** SQL Server did not answer its health check within the limit, 30 seconds by default, or reported an error at the configured level [HA-11](sources.md#ha-11).
- **Also consider:** Low memory, a memory dump, a missing login or permission for the Windows SYSTEM account [HA-18](sources.md#ha-18), or a driver running inside SQL Server that hangs [HA-16](sources.md#ha-16).
- **Do not conclude:** That a damaged or offline database would trigger a failover. Database-level detection is off by default [HA-28](sources.md#ha-28).

### DG-32 A node left the cluster, or quorum was lost

- **Evidence:** Windows events 1135 and 1177 [HA-02](sources.md#ha-02).
- **Usually means:** Heartbeats were missed, or too few votes were left. Without a majority the cluster stops, and its groups go down whatever the state of SQL Server [HA-22](sources.md#ha-22), [HA-23](sources.md#ha-23).
- **Also consider:** A paused virtual machine, a witness that cannot be reached, or security software interfering with the cluster. Sean Gallardy describes that last case from experience [HA-17](sources.md#ha-17).
- **Check next:** The live heartbeat settings. Defaults depend on the Windows version [HA-19](sources.md#ha-19).
- **If confirmed:** Fix the network or host. Higher limits hide the fault and slow the detection of real failures [HA-20](sources.md#ha-20). For Azure virtual machines Microsoft recommends allowing 40 missed heartbeats [HA-21](sources.md#ha-21).

### DG-33 Automatic failover did not happen

- **Evidence:** Cluster log, and `is_failover_ready` for each database.
- **Usually means:** One of several conditions was not met. Common ones:
  - The group reached its limit of failures [HA-26](sources.md#ha-26). Microsoft pages give different defaults [HA-24](sources.md#ha-24), [HA-25](sources.md#ha-25), so ask for the live value.
  - One database was not synchronized. That blocks automatic failover of the whole group [HA-27](sources.md#ha-27).
  - The replica was not set to synchronous commit with automatic failover.
  - The Windows SYSTEM account lacked permission on the target replica.
- **Often misread as:** A cluster fault.
- **Do not conclude:** Anything about the past from `is_failover_ready`. It shows the current state.
- **Do not suggest:** A forced failover. It can lose data and suspends the other copies [HA-29](sources.md#ha-29).

### DG-34 HADR_SYNC_COMMIT: commits waiting for a secondary

- **Evidence:** Change in the wait, and average time per commit.
- **Usually means:** The primary is waiting for synchronous secondaries to save the log [HA-31](sources.md#ha-31). Some of this wait is normal.
- **Often misread as:** A network problem, or a slow redo queue. Applying the changes on the secondary is not part of this wait [HA-33](sources.md#ha-33).
- **Also consider:** Network round-trip time [HA-34](sources.md#ha-34), slow log writes on the secondary, or a processor shortage on either side.
- **Check next:** Compare with a baseline. For a single request, the shown wait time restarts about every 2 seconds, so it can look too short [HA-32](sources.md#ha-32).
- **Do not conclude:** That an improvement is good news. After the session timeout, 10 seconds by default, the primary stops waiting for a synchronous secondary that does not respond [HA-13](sources.md#ha-13). Commits then get faster, and the data is no longer protected until that secondary reconnects. If the group is set to require a synchronized secondary, commits can wait instead. That last point is general knowledge and has no source here.
- **Typical size:** One Microsoft post from 2017 puts the normal wait on the primary in the tens of milliseconds [HA-58](sources.md#ha-58). Treat that as background. Distance changes it.
- **If confirmed:** Asynchronous commit removes the wait and also the guarantee of no data loss.

### DG-35 Log send queue: changes not yet sent

- **Evidence:** `log_send_queue_size` and send rate over time.
- **Usually means:** The secondary is missing recent changes. They would be lost if the primary failed and this copy took over. The log on the primary can also grow [HA-35](sources.md#ha-35).
- **Often misread as:** A fault whenever it is above zero. Watch the trend.
- **Also consider:** A burst of changes such as index maintenance, a slow network, or a suspended database.
- **Do not conclude:** That the copy is current because the lag reads 0. `secondary_lag_seconds` also reads 0 when data movement is suspended [HA-37](sources.md#ha-37). Always show it with the suspended state and the synchronization state. It measures saving the log, not applying it.
- **Data loss estimate:** The gap in `last_commit_time` is an approximation [HA-36](sources.md#ha-36). Label it as one.

### DG-36 Redo queue: changes sent but not yet applied

- **Evidence:** `redo_queue_size`, `redo_rate`, and waits of the redo sessions on the secondary.
- **Usually means:** The secondary applies changes more slowly than they arrive. Recovery after a failover would take longer.
- **Often misread as:** Slow storage. Reporting queries on the secondary can block it from applying schema changes [HA-40](sources.md#ha-40), [HA-41](sources.md#ha-41).
- **Version matters:** From 2016 to 2019, a limit of 100 parallel redo threads can leave some databases with one thread [HA-38](sources.md#ha-38). SQL Server 2022 assigns them by workload [HA-39](sources.md#ha-39).
- **Do not conclude:** That "synchronized" means the data is visible on the secondary. The commit waits until the log is saved, not until it is applied [HA-48](sources.md#ha-48).

### DG-37 A database is suspended or not synchronizing

- **Evidence:** `is_suspended`, the reason, and `synchronization_state_desc`.
- **Usually means:** Someone suspended it, a forced failover did, or an error did. Read the reason and the error log first.
- **Do not suggest:** Resuming a database after a forced failover without a warning. It rolls back changes that were never committed on the new primary. Microsoft suggests trying a database snapshot on a synchronous secondary first [HA-29](sources.md#ha-29).
- **See also:** DG-13. While a database is suspended, clearing of the log on the primary is delayed, so it can grow [HA-30](sources.md#ha-30).

### DG-38 Applications fail or slow down after a failover

- **Evidence:** Error messages from the application, and a comparison of the two servers.
- **Usually means:** Something at server level was not copied, such as logins or jobs. A login with a different internal ID leaves its database user orphaned [HA-50](sources.md#ha-50).
- **Also consider:** A client that reconnects slowly because `MultiSubnetFailover=True` is missing. Microsoft recommends it even within one subnet [HA-49](sources.md#ha-49). Temporary statistics on a readable secondary also disappear after a failover [HA-43](sources.md#ha-43), so plans may change. That last step is our inference.
- **Version matters:** Contained availability groups keep their own logins and jobs [HA-51](sources.md#ha-51).

### DG-39 Checks that change with the technology

| Setup | What changes |
| --- | --- |
| Failover cluster instance | One copy of the data on shared storage. The cluster may restart SQL Server in place before it moves [HA-54](sources.md#ha-54). TempDB on a local disk needs the same path on every node [HA-53](sources.md#ha-53) |
| Distributed availability group | Never fails over automatically. Its state is visible in SQL Server only, not in the cluster [HA-55](sources.md#ha-55) |
| Log shipping | Never fails over automatically [HA-56](sources.md#ha-56) |
| Linux | An external manager such as Pacemaker controls failover [HA-57](sources.md#ha-57). There is no Windows cluster log to ask for |

## Limits for Query Analyzer

- **Read state from the primary.** On a secondary, the replica state view shows only local information [HA-45](sources.md#ha-45).
- **Check sparingly.** Most availability group views read the cluster registry, so frequent polling can load the cluster service [HA-47](sources.md#ha-47). The approved interval is still to be decided.
- **Permission:** SQL Server 2022 and later need `VIEW SERVER PERFORMANCE STATE` for the database state view [HA-46](sources.md#ha-46).
- **Never do:** Fail over, resume, suspend, change a timeout or change an Extended Events session.
- **Missing history is normal on a secondary.** Query Store for readable secondaries is a preview in SQL Server 2025 [HA-44](sources.md#ha-44).
