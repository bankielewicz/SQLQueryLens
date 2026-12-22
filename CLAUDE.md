# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md
@ADD.md

AGENTS.md is the working agreement (scope, data safety, verification, handoff) and takes precedence. The notes below add to it.

## Current state

The product is a planned SSMS extension that proves a SQL rewrite is both correct and faster. The portable contracts in `src/QueryAnalyzer.Core` and a worker in `src/QueryAnalyzer.Worker` exist. The worker negotiates, batches and cancels but has no real operations; U05 and U11 add the first. There is no SSMS extension, SQL collector or package.

- The user approved building the extension on 2026-12-21, although Microsoft does not support third-party SSMS extensions. Vendor support no longer blocks F01.2, but F01.1 is still open and comes first. Installing anything in a live SSMS profile still needs separate approval.
- Phase 1 ships as R1 Offline MVP, R2 Verified rewrites, then R3 Live evidence and pilot. R1 opens no SQL connection. Check a card's release before starting it.
- The host shell is shared with the Studio project in `../SSMS`. Where that code lives is still open and must be settled in F01.2. That folder was not found on 22 December 2026.

Run the `/ssms-extension:develop` skill before any SSMS extension work, including installs and troubleshooting. Run `/ssms-extension:mockup` before drawing or changing a screen. Both belong to the project plugin in `.claude/skills/ssms-extension`, which relies on `docs/ssms-extension.md`, the sourced guide. `spikes/host-probe` is a test extension for F01.1 that builds but has not been loaded in SSMS.

Read `docs/host-evidence.md` before touching anything host-related, and `docs/handoffs/` for what is done and what is next. The latest record is `2026-12-22-ci-and-test-first.md`, which covers the CI workflow, coverage floor and test-first rules. `2026-12-22-ssms-extension.md` covers the extension research, host probe and plugin. The latest finished task is F03.3, and the next task is F03.4. Several records share that date, so do not rely on file order. Update this line with each handoff.

## Test first, then review

Every code change follows the section of the same name in `AGENTS.md`: failing test, code, refactor, coverage, then a review by someone who did not write it. This applies even when the request does not mention tests. In Claude Code:

- **Red:** a failing test prints `FAIL`, its name and the exception type. Show that line before you write the code. Python tools use `unittest`.
- **Review:** start a fresh agent to review the full diff without changing it. Give it the task, the acceptance criteria and the review procedure, not your conclusions. The `/code-review` skill can add findings, but a review by the session that wrote the change is a self-review.
- **Done** means that the tests and coverage pass and that the review findings are settled. Otherwise say which step is open.

## Commands

From the repository root:

```sh
dotnet build tests/QueryAnalyzer.Core.Tests -c Release -warnaserror
dotnet run --project tests/QueryAnalyzer.Core.Tests -c Release --no-build
dotnet tool restore                          # once, for the coverage tool
py -3 tools/check_coverage.py                # builds, runs the same tests, needs 90% branch coverage per project
py -3 -m unittest discover -s tools          # tests of the checking tools, including check_vsix.py
pwsh -NoProfile -File tools/Test-InstallScript.ps1   # tests Test-HostProbe.ps1 with stand-ins, about 35 s; close SSMS first
py -3 tools/check_plan.py    # backlog consistency only, not product tests
```

- The test project is a console executable with its own tiny runner. `dotnet test` does not apply, and there is no filter for running a single test: every run executes all of them in a moment. Judge the result by the exit code. `FAIL` lines go to stderr with the test name and exception type, no message.
- The worker tests start the test executable again as a worker (`--worker`) with the synthetic operations in `SyntheticWorker.cs`. `-- --measure` prints cancel time, batch volume and start time instead of running tests. Bound every wait and every loop over worker messages, because a broken worker can send batches forever.
- An ordinary coverage run silently leaves out the worker. `docs/ci-workflows.md` explains why, and lists the GitHub workflows to adopt. `.github/workflows/ci.yml` is the first.
- `--no-build` runs the last binary, and fixtures are copied to the output at build time. Rebuild after editing code or fixtures.
- There is no `global.json`, so `dotnet` uses the newest installed SDK, which may not be .NET 10. Record `dotnet --version` with any reported result. Pinning the tooling is backlog item F04.

Formatting check, once per project (Core, Worker and tests):

```sh
dotnet format whitespace src/QueryAnalyzer.Core/QueryAnalyzer.Core.csproj --verify-no-changes --no-restore
dotnet format whitespace src/QueryAnalyzer.Worker/QueryAnalyzer.Worker.csproj --verify-no-changes --no-restore
dotnet format whitespace tests/QueryAnalyzer.Core.Tests/QueryAnalyzer.Core.Tests.csproj --verify-no-changes --no-restore
```

Read-only view of a task's prerequisites. Pass only task IDs with recorded evidence to `--done`; omit the ID to list the earliest ready sprint:

```sh
py -3 docs/05-plugin/skills/plan-task/scripts/plan.py --root . F03.5 --done F03.1 F03.2 F03.3
```

## Architecture

The intended flow is a thin SSMS adapter (`QueryAnalyzer.Host`) calling a cancelable local worker (`QueryAnalyzer.Worker`), with read-only collectors (`QueryAnalyzer.SqlServer`) supplying evidence, all exchanging Core's contracts. Create those projects only when there is real code for them. The host targets .NET Framework 4.8 and the worker is planned as self-contained .NET 10, so the host cannot reference Core. The shared contract is the **versioned JSON**, not the assembly: a host on another runtime maps the same JSON and checks its mapping against `tests/fixtures/evidence-v1` and `worker-v1`.

One `Observation` is one metric in one capture. It has a target and capture epoch, an optional statement → plan → operator chain, and a metric whose reading is exactly one of `Measured`, `Estimated` or `Unavailable`. That split is how a real zero, an estimate and a missing value stay distinct.

`Observation.cs` holds plain records with no validation. `ObservationJson.cs` is the only enforcement point and validates on both read and write, so constructing a record proves nothing. When changing the contract:

- A new enum must be registered as `EnumName<T>` in `Options.Converters`. Otherwise it is written as a number.
- Deserialization is strict: unknown, duplicate and missing required fields are rejected. Existing v1 readers therefore reject any payload that carries a newly added field, even an optional one.
- Cross-record rules live in `CheckScope` and `CheckMetric`. For example, Query Store requires database scope, any native Query Store ID requires a database identity, and a measured operator reading requires an actual plan.
- Invalid evidence always surfaces as `JsonException`. Keep payload contents out of the message.
- Worker messages use the same serializer options, so the enum and strictness rules apply to them too. `EvidenceBatch` rows are validated by expanding them to observations. Do not add a second set of rules.
- Update `docs/evidence-contracts.md`, which documents the meaning of each record and the size and depth limits.

`WorkerProtocol` frames and checks messages, and `WorkerHost` runs them. Read `docs/worker-protocol.md` before changing either, and keep these properties:

- One thread only reads and one only writes. Nothing on the reading thread may write to the pipe or wait for an operation, or a cancel would go unseen.
- Every request ends with exactly one `completed` or `stopped`, and nothing follows it. `End` decides this under the lock, so the first cause wins.
- A cancel or time limit is answered before the operation stops. The tests include operations that ignore their token.
- `hello`, `welcome` and `refused` ignore unknown fields so that future versions can still be refused readably. Later messages are strict.
- `tests/fixtures/worker-v1/messages.json` holds one example of every message. Add to it when you add a message. The tests expect exactly one of each type.
- `tests/fixtures/responses-v1/*.json` hold complete fixed responses for plan cache, Query Store and Showplan. `ResponseDoubles.cs` replays them as `double.*` operations in the test worker only. Their operation and metric names are provisional.

Most tests in `Program.cs` are `Reject(name, fixture, mutation)`: take a valid fixture, break one thing, expect `JsonException`. Accepted cases use `Test`. Those on an unmodified fixture call `RoundTrip`, which requires the re-serialized JSON to equal the fixture. The span and digest in `measured-zero.json` are computed from the three-statement batch in `Program.cs` and `docs/host-evidence.md`, and `docs/evidence-contracts.md` quotes the offsets. Change them together.

## Backlog and documents

- Work is organized as epic (`E01`) → item (`F01` enabler or `U01` user story) → task (`F01.1`). Items link to PRD requirement IDs such as `SEC-01`, and one requirement can need several items. Cited PRD page numbers come from the original PDF; `docs/PRD.md` marks the start of each page with a line such as `19    /    TECHNICAL ARCHITECTURE`.
- `docs/PRD.md` (1.1) and `backlog/` are maintained. The 1.0 PDF, Word and Excel files and the 1.0 CSVs in `docs/03-phase-1` are frozen.
- Cards and CSVs describe the plan, never progress. Completion evidence is in `docs/handoffs/`.
- `backlog/source/*.csv`, the cards and `backlog/index.md` repeat the same facts, so change them together. `tools/check_plan.py` hardcodes the counts (35 requirements, 51 cards, 250 tasks). It also checks that cards contain their CSV task text, no card depends on a later release, and no role exceeds eight days in a sprint.
- `docs/diagnostics/` is sourced research on diagnosing SQL Server problems. The starting list of edge cases is approved, but a case becomes required only after its example runs on the F02 lab. No entry becomes a product rule before a DBA completes `review.md`, and the entry numbers (DG) are not approved. Each code such as `WAIT-23` links to a claim in `sources.md`. Change a claim there and check every page that cites it.
- `docs/figures/mvp-*.png` (R1) and `r2-*.png` (R2) are generated. Edit `docs/figures/source/mvp_mockups.py` and rerun it in background Blender using the command in its header. Name the images you changed to render only those.
- The SSMS Project Workflow plugin named in AGENTS.md is a Codex plugin. In Claude Code, read and follow the matching procedure in `docs/05-plugin/skills/<name>/SKILL.md`: `plan-task`, `run-task`, `review-change`, `fix-findings`, `verify-acceptance` or `record-handoff`. Treat that folder as read-only.
- `docs/SHA256SUMS.txt` (run from `docs/`) has one known failure: `03-phase-1/SSMS-P1-Backlog-CSVs.zip` is absent. Do not regenerate the manifest or recreate the zip to clear it.
- If the folder is not a Git repository, "review the diff" means comparing against saved originals and recording a changed-file list with SHA-256 hashes, as the existing handoff does.
