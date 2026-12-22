# Start one of these tasks

F03.1 to F03.3 are complete. F01.1 is still open and comes before F01.2. The current starting points are F01.1 and F03.4. Use the [reusable request](next-change.md) for F03.4.

## Primary task • F01.1 on a Windows test machine

```text
Read AGENTS.md, backlog/items/F01.md and the Host and platform support section of docs/PRD.md. Work on F01.1 only.

Building without vendor support was approved on 21 December 2026. Confirm the standard VSIX registration, signing and removal route for the candidate SSMS build, and which public interfaces work for a dockable tool window. Inspect the available OS, SSMS, Visual Studio build tools, SDK and framework versions using read-only checks. Record authoritative source URLs and the versions they apply to. Separate what is documented from what has actually been observed.

Fill docs/host-evidence.md with available evidence, constraints, unverified items and a recommendation for F01.2. If this machine cannot test SSMS, mark the Windows checks unverified and provide precise steps for the test VM. Do not infer SSMS support from Visual Studio support. Install a test package only in a disposable profile and only after approval. Do not modify SSMS or access SQL Server.

Return the changed files, evidence, blockers and the smallest next experiment. Do not start F01.2 yet.
```

## Completed • F03.1 in a portable development environment

```text
Read AGENTS.md, backlog/items/F03.md and the data model in docs/PRD.md. Work on F03.1 only, independently of the host.

Define the smallest versioned C# contracts for target, capture epoch, statement, plan, metric, units, UTC observation time, source, quality and missing-value reason. Provide synthetic examples of measured zero, unavailable and estimated metrics. Record how future adapters can share them without SSMS assemblies.

Check the available .NET tooling first. If a suitable SDK exists, implement the portable contract library with serialization round-trip tests. Use the installed supported SDK and document any tentative target. If none is available, produce the contract specification, JSON fixtures and an exact implementation checklist. State which build or test checks could not run. Do not add an SSMS package, database access, UI, IPC or live credentials.

Run relevant checks and summarize the diff and any assumptions. Leave F03.2 and F03.3 for later.
```

## Follow-up • F01.2 after F01.1 passes

```text
Read AGENTS.md, backlog/items/F01.md and docs/host-evidence.md. The build is approved without vendor support. Propose where the host shell shared with the Studio project should live and whether to ship one VSIX or two, then wait for that decision. Implement only the minimum F01.2 prototype. Add one dockable Query Analyzer pane that accepts an explicit synthetic selection or a clearly labeled paste fallback. Include cancellation and no SQL connections. Document build, test-profile installation and removal steps. Do not change the real user profile or install anything without approval.

Build and run available tests. Keep observed Windows checks separate from untested steps. Use the standard VSIX route and public interfaces only. If one fails, report the specific gap and the smallest safe verification step.
```
