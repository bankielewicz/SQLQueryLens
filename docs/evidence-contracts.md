# F03.1 • One scoped observation

[F03.1](../backlog/items/F03.md) defines the evidence shared by a future client,
worker and collectors. It follows [PRD pp. 19–22](PRD.md#local-analysis-with-optional-services).
The unit of exchange here is **one metric in one capture**. Each example can be
read and written without a server, an editor, a plan parser or an SSMS assembly.

## Using version 1

Use the [records](../src/QueryAnalyzer.Core/Observation.cs) and
[ObservationJson](../src/QueryAnalyzer.Core/ObservationJson.cs) together. The
boundary validates both directions. Constructing a record alone does not verify it.

```csharp
using QueryAnalyzer.Core;

Observation observation = ObservationJson.Deserialize(json);
string checkedJson = ObservationJson.Serialize(observation);
```

Core uses the installed [.NET 10 LTS](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core) line provisionally. It has no package
references. A compatible worker can reference Core. A host adapter targeting
a different runtime can map the same versioned JSON and check its mapping
against the fixtures. Keep editor APIs, live sessions, credentials and raw
SQL or XML out of the observation. Consumers must supply opaque aliases and
sanitized identifiers. The codec cannot verify permissions or redact free text.

| Record | Meaning |
| --- | --- |
| Target | A stable key in an instance, database or offline scope, plus a principal alias. Include the engine build and compatibility when known. Query Store requires database scope. Database scope and all native Query Store IDs require a database identity. An offline key identifies the local evidence. |
| CaptureEpoch | Source, mode, UTC collection bounds, local zone and source reset epoch. Omit an unknown epoch. Never infer counter continuity or match across restores from two absent epochs. |
| Statement | A local key within the capture. Preserve module, token fingerprint, context settings and native Query Store IDs where available. A span requires a document digest, zero-based start, length and explicit offset unit. A hash alone cannot establish identity. |
| Plan and PlanOperator | Link the plan to its statement, keep the native ID or handle, generation, shape and dispatcher relation when known. Node numbers are local to that statement and plan. A target-only observation may omit the entire chain. |
| Metric | Name, native unit, observation grain, UTC interval, execution type when known, source quality and one reading. Observation time can precede collection. Equal endpoints represent a point. Coverage and freshness are independent. |

## Synthetic examples

| Fixture | Evidence retained |
| --- | --- |
| [Measured zero](../tests/fixtures/evidence-v1/measured-zero.json) | Query Store CPU time of 0 microseconds with five samples. The document digest covers the three lines in the [host smoke test](host-evidence.md) as UTF-8 with LF after every line. Offset 24 and length 26 select the second statement in UTF-16 code units. |
| [Unavailable](../tests/fixtures/evidence-v1/unavailable.json) | A compiled cached node has no recorded actual rows. `notCaptured` carries no number. The capture is both partial and stale. |
| [Estimated](../tests/fixtures/evidence-v1/estimated.json) | An offline plan estimates 12.75 rows. The time describes inspection of the file. No execution, runtime sample count or database identity is inferred. |

Only a measured reading may carry a nonnegative sample count. An omitted
count means unknown. Actual plans can also contain estimates. A measured
operator counter requires an actual plan. A separately measured Query Store
interval may refer to a compiled plan.

## Response doubles

The [response doubles](worker-protocol.md#response-doubles) show how several
observations describe one source. They are not output from SQL Server. The
metric names are provisional until U05, U11 and the R3 collectors use them.

| Metric | Meaning in the doubles |
| --- | --- |
| `planSize`, `cacheLookups` | Belong to the cached plan, not to one statement. They are sent once for each plan handle. |
| `executionCount`, `totalCpuTime` | Totals for one statement since the start of the observed range |
| `meanDuration` | Mean for one interval and outcome. The sample count is the number of executions, so rows can be combined into a weighted mean. |
| `actualRowsRead`, `actualRows`, `logicalReads` | Totals for one operator in one run of the query, over all its executions and threads. The sample count is the number of query runs, not operator executions. Rows read and rows returned are different counts. |
| `estimatedRowsRead`, `estimatedRows` | Estimates for **one** execution of the operator. Do not compare them with actual totals when the operator runs more than once, as in the inner side of a nested loop. A parallel plan counts one execution per thread, so do not multiply by that count. |

U11 must confirm the two operator rows with real plan files. They describe
common practice, and the review found no Microsoft page that states them.

Three rules follow from how SQL Server stores this evidence:

- **Cached plans:** The creation time and plan generation come from the
  statement counters. Without those counters, omit the generation and use a
  point in time. `cacheLookups` always has a point in time, because its source
  does not say when counting began.
- **Open intervals:** Query Store can return several rows for the interval that
  is still open. End its range at the capture time and mark it `partial`. The
  double uses one-hour intervals, but the length is a database setting.
- **Intervals without rows:** The query may simply not have run. In the double,
  11:00 to 12:00 has no rows and no message. Use `noCoverage` only with a known
  cause, such as a time before the oldest stored data.

Version 1 has no place for a value that belongs to a whole plan with several
statements. The cache double therefore puts it on the first statement that uses
the plan. U20 must confirm this or change the contract.

## Format and limits

Version 1 uses camel-case names, UTC timestamps ending in `Z` with up to seven
fractional digits, signed 64-bit counts and exact .NET decimal values. Unknown
optional metadata may be omitted. Reject duplicate, missing required or
unrecognized fields, contradictory reading shapes and invalid parent links.
Treat a `JsonException` as invalid evidence. Keep payloads out of diagnostics.

The provisional local codec limits a single JSON observation to 64 KiB in UTF-8
and depth 8. The caller must bound any input stream before constructing the
string. These limits apply only to this data shape. The worker sends
observations in batches that share one header. The
[worker protocol](worker-protocol.md) covers those batches, message limits,
version negotiation and cancellation. File budgets remain a separate task.
