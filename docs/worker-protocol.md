# Worker protocol

The SSMS host sends heavy work to a separate local process, the worker. This page describes how they talk. Protocol version 1 is provisional until a host ships.

The code is in [`src/QueryAnalyzer.Worker`](../src/QueryAnalyzer.Worker/WorkerHost.cs) and [`WorkerProtocol.cs`](../src/QueryAnalyzer.Core/WorkerProtocol.cs). [`messages.json`](../tests/fixtures/worker-v1/messages.json) has one example of every message. The worker has no real operations yet. U05 and U11 add the first ones.

## Connection

The host starts the worker and keeps both ends of its standard input and output. These inherited pipes have no name, so another process cannot look them up and connect. That keeps the channel within the user and session that started the worker. This follows from the design. F03.5 must still test it with a different local user.

Each message is a 4-byte little-endian length followed by that many bytes of UTF-8 JSON. The reader checks the length before it allocates memory. The `type` field says which message it is.

The host is a .NET Framework 4.8 program and cannot reference Core. It must map the same JSON and check its mapping against the fixtures.

## Messages

| From | `type` | Meaning |
| --- | --- | --- |
| Host | `hello` | Lists the protocol versions the host supports. Always first. |
| Worker | `welcome` | Confirms the version and lists the evidence schema, worker build and operations. |
| Worker | `refused` | No shared version. Contains a sentence the host can show. The worker then exits. |
| Host | `request` | Starts one operation, with an ID, target and time limit. |
| Host | `cancel` | Stops the request with that ID. Unknown IDs are ignored, because the final message may already be on its way. |
| Worker | `batch` | Rows that share one capture and at most one statement and plan. |
| Worker | `completed` | The request succeeded. Gives coverage, warnings and a token for the next page if there is one. |
| Worker | `stopped` | The request did not succeed. Gives a reason and a readable message. |
| Worker | `faulted` | The host sent something invalid or stopped reading. The session is over and the worker exits. |

Every request ends with exactly one `completed` or `stopped`, unless the session ends first. Nothing follows that message for the request. The first cause to end a request wins. A request that finishes just before a cancel arrives can therefore still report `completed`.

`stopped` means that no more results will come. It does not prove that the work has ended. The worker answers a cancel or time limit at once and then asks the operation to stop. A later SQL operation must report separately whether the server stopped its command.

The reasons for `stopped` are `canceled`, `timedOut`, `failed`, `busy`, `unsupportedOperation`, `incompatibleSchema` and `invalidEvidence`. `failed` reports the exception type only, because an exception message can contain SQL. `invalidEvidence` means that the worker blocked a batch or completion that broke the contract.

## Versions

The protocol version covers these messages. The evidence schema version covers the [observations](evidence-contracts.md) inside them. They change independently.

`hello`, and the `welcome` or `refused` reply, ignore fields they do not know. Two versions with nothing in common can then still say so. Every later message is strict, like the evidence format.

## Batches

A batch sends the shared header once. `EvidenceBatch.ToObservations()` turns each row back into a version 1 observation, and each one must pass the same checks as a separate observation, including the 64 KiB limit. The target must be the one the host asked about.

## Response doubles

The three files in [`responses-v1`](../tests/fixtures/responses-v1) hold fixed answers, so host and collector work can start before the real operations exist. Each file is a list of requests with the complete response to each one.

| File | What it contains |
| --- | --- |
| [`planCache.json`](../tests/fixtures/responses-v1/planCache.json) | Two statements that share one cached plan, and one plan without statement counters |
| [`queryStore.json`](../tests/fixtures/responses-v1/queryStore.json) | Two pages. An open hour with two rows for the same plan and an aborted run, then an older hour and the hour before the oldest data |
| [`showplan.json`](../tests/fixtures/responses-v1/showplan.json) | Two imported plan files. The first has actual plans for two statements, one of them without runtime counters. The second has estimates only. |

A host can read the files directly. To get the same answers from a real process, start the test program with `--worker` and request `double.planCache`, `double.queryStore` or `double.showplan`. It answers only for exactly the target and page in the file, and reports `failed` for any other. The worker's own check is looser. It compares only the key, scope, principal and database of the evidence with those of the request. The shipped worker does not contain these operations.

The operation and metric names in these files are provisional. The [evidence contract](evidence-contracts.md#response-doubles) explains the metrics.

## Limits

| Limit | Value |
| --- | --- |
| Message size | 1 MiB, with JSON nested up to 8 levels. Greetings may nest up to 64. |
| Rows in a batch | 1 to 1,000 |
| Active requests | 4. A fifth gets `busy`. |
| Running operations | 8, including ones that were told to stop but have not returned. After that, new requests get `busy`. |
| Batches waiting to be sent | 4. The operation then waits. |
| Messages waiting to be sent | 256. The worker then ends the session, because the host is not reading. |
| Time limit for a request | 1 ms to 10 minutes |
| Wait for unsent messages at exit | 1 second |
| Request ID and operation name | 128 characters |

## What the host must do

- Set `DOTNET_EnableDiagnostics=0` in the worker's environment. Without it, .NET opens a [named diagnostic pipe](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/diagnostic-port) for the process. Microsoft documents [only the environment variable](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/debugging-profiling) for this setting.
- Keep reading the worker's output. The worker still acts on a cancel when the pipe is full, but its reply has to wait.
- Set a deadline for the `welcome` message.
- Compare `evidenceSchemaVersion` in `welcome` with the version the host reads. If they differ, show an error and stop. The two sides can agree on a protocol version and still use different evidence.
- Treat batches as partial until `completed` arrives. After sending `cancel`, ignore further batches for that request.
- Close the worker's input to stop it. Closing only its output is not enough. In a test on Windows, the worker kept running.
- Retry shortly after `busy`. Canceling and restarting quickly can cause it. If it continues with no active requests, earlier operations are stuck. Restart the worker, because it cannot force an operation to stop.
- End the process if no final message follows a cancel or time limit.
- Treat the end of the output, or a cut-off message, without a final message as a crash. Show an error.
- Do not log the worker's error output. It could contain payload text.

The worker exits when its input closes, even if an operation is still running. It first allows up to one second for waiting messages to be sent. The exit code is 0 for a normal close, 2 after a fault and 3 after a refusal. If the host is not reading, `faulted` can be lost but the exit code is still correct.

## Measurements

Measured on 21 December 2026 on one Windows 11 development machine, with synthetic data. Treat them as a guide, not a guarantee.

| Measure | Result |
| --- | --- |
| Cancel sent to `stopped` received, 100 runs | Median 0.1 ms, longest 4.3 ms. NFR-05 allows 250 ms. |
| 40,000 rows in batches of 500 | 502 ms and 10.4 MiB. The same rows as separate observations are 23.4 MiB. |
| Size of one batch | 132 KiB for 500 rows, 263 KiB for 1,000 rows |

The reply does not depend on the operation, so a slow one cannot delay it. Real operations must still check for cancellation, or they keep using a slot and the processor.

The worker can be packaged in several ways. All of these are self-contained builds for 64-bit Windows, except the first. Start time is from launch to `welcome` over 20 runs.

| Package | On disk | Zipped | Start, median | Start, longest |
| --- | --- | --- | --- | --- |
| Needs .NET 10 installed | | | 105 ms | 116 ms |
| Folder of 192 files | 80.7 MB | 37.0 MB | 110 ms | 199 ms |
| Single file | 73.6 MB | 33.0 MB | 117 ms | 316 ms |
| Single file, compressed | 37.6 MB | 32.3 MB | 159 ms | 858 ms |
| Folder, precompiled | 80.8 MB | 37.1 MB | 111 ms | 225 ms |

A self-contained worker starts about as fast as one that needs .NET installed. A zip of it is roughly 32 to 37 MB. No VSIX has been built yet. F01.5 can choose the form. Trimming was not tried, because it needs different JSON code.

To repeat the first table, build the tests and run:

```sh
dotnet run --project tests/QueryAnalyzer.Core.Tests -c Release --no-build -- --measure
```

Add the paths of published workers to the end of the command to measure their start times.

## Not settled

- How a request carries SQL text or plan XML. A plan can be up to 20 MiB, which is larger than one message. U02, U05 and U11 must decide.
- Behavior inside SSMS. No host has connected to this worker yet.
