I would approach this by using **Codex as your software engineering team, with you acting as the product owner and SQL Server subject matter expert.**

We have already completed much of the preparation that makes Codex effective. We have a PRD, technical architecture, development backlog, acceptance criteria and sprint plan.

The next step is to give Codex a structured repository and begin implementing small, independently testable pieces.

# 1. Download the Codex starter project

I've prepared a starter repository specifically for this project.

**[Download the SSMS Query Analyzer — Codex Starter Kit](sandbox:/workspace/output/SSMS-Codex-Starter.zip)**

It contains:

- `AGENTS.md` with persistent instructions for Codex.
- The complete PRD converted into searchable Markdown.
- All 48 individual development work items.
- All 238 technical tasks.
- The original backlog CSV files.
- UI mockups and the architecture diagram.
- Copy-ready Codex implementation prompts.
- A host compatibility assessment template.
- A validated backlog consistency checker.
- A .NET-oriented `.gitignore`.

This is a planning and development starter repository. The extension itself has yet to be implemented.

# 2. Establish your development environment

I recommend using Codex locally on a Windows development machine, supplemented by Codex Cloud for independent development tasks.

| Software | Purpose |
|---|---|
| Windows 11 or Windows development VM | SSMS development and testing |
| SSMS 22 | Proposed initial target, subject to compatibility verification |
| Visual Studio | Extension development and debugging |
| .NET SDK | Analysis engine and supporting libraries |
| Git | Source control |
| GitHub | Private repository and pull requests |
| Codex | Implementation, testing, documentation and reviews |
| SQL Server 2022 Developer Edition | Primary development database |
| SQL Server 2019 Developer Edition | Compatibility testing |
| AdventureWorks or WideWorldImporters | Sample workloads |

The exact Visual Studio version, .NET target frameworks and extension SDK should be determined during the first compatibility investigation.

### Local Codex versus Codex Cloud

| Development activity | Recommended environment |
|---|---|
| SSMS installation and extension loading | Local Windows |
| Dockable tool windows | Local Windows |
| Editor integration | Local Windows |
| Execution plan XML parser | Either |
| T-SQL analysis engine | Either |
| Recommendation rules | Either |
| Automated unit tests | Either |
| Documentation | Codex Cloud |
| Independent code reviews | Either |
| Live SQL Server integration tests | Isolated SQL Server environment |

The current Linux cloud environment can develop portable components, but it cannot verify native Windows SSMS integration.

# 3. Create your Git repository

Extract the starter kit into a development directory, for example:

```text
C:\Development\ssms-query-analyzer
```

Open PowerShell in that directory and initialize Git.

```powershell
git init -b main

git add -- .gitignore AGENTS.md README.md backlog docs prompts tools

git commit -m "Initial PRD and Phase 1 development backlog"

git switch -c spike/f01-host-feasibility
```

I would also create a **private GitHub repository** for the project.

Then open the project folder in Codex. If you are using the [Codex CLI](https://developers.openai.com/codex/cli/), start it from the repository root.

```powershell
codex
```

# 4. Give Codex persistent project instructions

One of the most important files in the starter kit is `AGENTS.md`.

Codex uses this file to understand the project's working conventions and expectations across development sessions.

For this project, I've included instructions covering:

- Architecture and separation of responsibilities.
- SQL Server connection safety.
- Sensitive query information.
- Read-only diagnostic operations.
- Execution plan interpretation.
- Performance requirements.
- Cancellation and asynchronous operations.
- Testing requirements.
- Backlog traceability.
- Development scope.
- Completion reporting.

For example, Codex is instructed to distinguish estimated execution plan costs from measured runtime performance and to avoid automatically executing SQL being analyzed.

As the application develops, this file should evolve to include established build commands, coding standards and architectural decisions.

[Codex AGENTS.md documentation](https://developers.openai.com/codex/guides/agents-md/)

# 5. Start with the most important technical investigation

Before developing the query analyzer, I would establish whether the proposed SSMS extension integration is viable.

This is **F01 — Prove the SSMS host** from our backlog.

SSMS uses Visual Studio shell technology, but that alone does not establish that a particular Visual Studio extension mechanism is supported by the selected SSMS release.

We need to establish this early because it influences the application's architecture, deployment and maintenance.

## Your first Codex prompt

Copy the following into Codex with the starter repository open.

```text
You are the senior software architect and lead C# developer
for the SSMS Query Analyzer project.

Read the following files:

- AGENTS.md
- README.md
- docs/PRD.md
- backlog/items/F01.md

We are beginning Phase 1, Sprint 1.

Work exclusively on task F01.1 — SSMS host feasibility.

Investigate:

1. The installed SSMS version and architecture.
2. Supported third-party extension mechanisms.
3. Visual Studio and SDK requirements.
4. Compatible .NET target frameworks.
5. Package registration and signing requirements.
6. Dockable tool window support.
7. SQL editor integration capabilities.
8. Access to selected SQL text.
9. Object Explorer integration capabilities.
10. Installation, deployment and uninstallation options.

Use authoritative Microsoft documentation where available.

Distinguish documented support from experimentally observed
behavior and unverified assumptions.

Update docs/host-evidence.md with your findings.

Recommend the smallest viable proof of concept and identify
any architectural constraints.

Do not modify the SSMS installation, install packages,
connect to SQL Server or begin implementing the complete
application.

Provide a written technical recommendation, evidence,
risks and next steps.
```

This prompt is also included in the starter kit.

# 6. Build the first proof of concept

Once the host investigation establishes a viable route, the first working feature should be deliberately small.

### Expected result

```text
┌──────────────────────────────────────────────────────────┐
│ SQL Server Management Studio                             │
├──────────────────────────────────────────────────────────┤
│                                                          │
│ SELECT CustomerID, CustomerName                          │
│ FROM dbo.Customers                                       │
│ WHERE CustomerID = 123;                                  │
│                                                          │
├──────────────────────────────────────────────────────────┤
│ Query Analyzer                                  [X]      │
├──────────────────────────────────────────────────────────┤
│                                                          │
│ Selected SQL statement                                   │
│                                                          │
│ SELECT CustomerID, CustomerName                          │
│ FROM dbo.Customers                                       │
│ WHERE CustomerID = 123;                                  │
│                                                          │
│ Status: Ready                                            │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

The proof of concept needs to demonstrate that we can:

- Load the extension.
- Open a dockable tool window.
- Receive selected SQL or explicitly pasted text.
- Display the SQL without executing it.
- Close and reopen the window.
- Uninstall the extension cleanly.
- Preserve normal SSMS functionality.

## Second Codex prompt

```text
Read AGENTS.md, backlog/items/F01.md and
docs/host-evidence.md.

Proceed with F01.2 if the documented host integration
approach has been verified and approved for testing.

Implement the smallest viable SSMS extension prototype.

Requirements:

- Use C#.
- Create a dockable Query Analyzer tool window.
- Provide a command to open the window.
- Support selected SQL text where the host permits it.
- Provide an explicit paste fallback.
- Display the selected SQL in a read-only control.
- Support cancellation of simulated background work.
- Do not establish database connections.
- Do not execute SQL.
- Do not introduce query analysis features yet.

Create the solution and project structure required for
this prototype.

Document build, debugging, test installation and removal.

Run all available builds and tests.

Report what was verified, what remains unverified and
any limitations of the host integration.

Keep the implementation limited to this work item.
```

# 7. Develop the analysis engine independently

The architectural decision I would prioritize is keeping the SQL analysis functionality independent of SSMS-specific code.

That allows Codex to develop and test the analysis engine without repeatedly launching SSMS.

### Proposed solution structure

```text
SSMSQueryAnalyzer/
│
├── AGENTS.md
├── README.md
├── SSMSQueryAnalyzer.sln
│
├── docs/
│   ├── PRD.md
│   ├── architecture/
│   └── decisions/
│
├── backlog/
│   ├── index.md
│   └── items/
│
├── src/
│   ├── QueryAnalyzer.Host/
│   ├── QueryAnalyzer.Core/
│   ├── QueryAnalyzer.SqlServer/
│   ├── QueryAnalyzer.PlanParser/
│   ├── QueryAnalyzer.SqlParser/
│   ├── QueryAnalyzer.Rules/
│   ├── QueryAnalyzer.Benchmarking/
│   ├── QueryAnalyzer.Reporting/
│   └── QueryAnalyzer.Worker/
│
├── tests/
│   ├── QueryAnalyzer.Core.Tests/
│   ├── QueryAnalyzer.PlanParser.Tests/
│   ├── QueryAnalyzer.SqlParser.Tests/
│   ├── QueryAnalyzer.Integration.Tests/
│   └── fixtures/
│
└── tools/
```

These are proposed project boundaries. Codex should create each project when its first implementation task requires it.

### Technology recommendations

| Component | Proposed technology |
|---|---|
| Programming language | C# |
| SSMS user interface | WPF, subject to host compatibility |
| Architecture | MVVM with separated analysis services |
| SQL Server connectivity | Microsoft.Data.SqlClient |
| T-SQL parsing | Microsoft.SqlServer.TransactSql.ScriptDom |
| Execution plan parsing | Streaming XML reader |
| Unit testing | xUnit |
| Local persistence | SQLite with appropriate encryption |
| Dependency injection | Microsoft.Extensions.DependencyInjection |
| Logging | Structured logging with sensitive-data filtering |
| CI/CD | GitHub Actions |

# 8. Use Codex to work on multiple development streams

One advantage of Codex is that you can have separate sessions working on independent features.

For Sprint 1, I would organize the work as follows.

| Codex session | Responsibility | Backlog ID |
|---|---|---|
| Session 1 | SSMS extension investigation | F01 |
| Session 2 | SQL Server development lab | F02 |
| Session 3 | Core architecture and data contracts | F03 |
| Session 4 | Build pipeline and packaging | F04 |
| Session 5 | Connection isolation and security | U01 |
| Session 6 | Safe file and XML processing | U02 |

Use separate Git branches or worktrees to isolate concurrent changes. Establish shared interfaces before integrating related components.

If you are developing this yourself, you can run these sequentially or delegate the independent portions to additional Codex sessions.

## Example parallel development prompt

```text
Read AGENTS.md, docs/PRD.md and backlog/items/F03.md.

Implement F03.1 — core evidence and data contracts.

Create a portable C# analysis library independent of SSMS.

Define the minimum required models for:

- SQL Server target identity
- Database identity
- Query statement
- Execution plan
- Plan operator
- Performance metric
- Capture timestamp
- Metric unit
- Evidence source
- Data quality
- Missing-value reason

Requirements:

- No dependency on SSMS assemblies.
- No database connections.
- No user interface.
- Distinguish measured zero from unavailable data.
- Distinguish estimated and actual measurements.
- Support serialization and deserialization.
- Include synthetic example data.
- Include automated unit tests.

Inspect installed development tools before selecting
target frameworks.

Run available tests and document the results.

Do not implement additional backlog items.
```

# 9. Establish a repeatable Codex development workflow

For every subsequent backlog item, I recommend using the same workflow.

```text
Select backlog task
         │
         ▼
Review requirements and dependencies
         │
         ▼
Implement the change
         │
         ▼
Write and execute automated tests
         │
         ▼
Independent Codex code review
         │
         ▼
Resolve findings
         │
         ▼
Validate acceptance criteria
         │
         ▼
Commit and merge
         │
         ▼
Update backlog and select next task
```

### Reusable implementation prompt

```text
Read AGENTS.md and backlog/items/U11.md.

Implement task U11.1 only.

Review its dependencies and acceptance criteria.

Inspect the existing architecture before making changes.

Implement the required functionality and automated tests.

Follow established project conventions.

Do not expand the scope, introduce unrelated libraries
or refactor unrelated functionality.

Run all relevant builds and tests.

Provide:

- Implementation summary
- Files created or modified
- Tests executed
- Test results
- Acceptance criteria satisfied
- Outstanding issues
- Recommended next task
```

### Independent code review prompt

```text
Perform an independent code review of the pending changes
for task U11.1.

Review the implementation against AGENTS.md and the
original product requirements.

Focus on:

- Functional correctness
- SQL Server compatibility
- Performance and memory consumption
- Thread safety
- Cancellation handling
- Exception handling
- Sensitive data exposure
- Test coverage
- Maintainability

Report findings by severity with file names, line numbers,
recommended corrections and suggested regression tests.

Do not modify the implementation during this review.
```

You can also use the Codex CLI's review command.

```powershell
codex review --uncommitted
```

# 10. What I would build first

After establishing host compatibility, I would prioritize the **offline execution plan analyzer** as the first substantial product feature.

It provides considerable functionality with relatively few external dependencies.

| Order | Feature | Milestone |
|---:|---|---|
| 1 | SSMS dockable window | Extension loads successfully |
| 2 | Core data contracts | Shared analysis architecture |
| 3 | Open `.sqlplan` files | Offline analysis begins |
| 4 | Parse Showplan XML | Structured execution plan model |
| 5 | Display operator tree | Visual plan navigation |
| 6 | Operator properties | Detailed performance inspection |
| 7 | Analysis rules | Automated findings |
| 8 | T-SQL parsing | Source code analysis |
| 9 | Read-only SQL connectivity | Connected analysis |
| 10 | Plan cache and Query Store | Workload investigation |

This is a suggested development sequence for a solo developer using Codex. The original sprint plan supports more parallel development.

---

# 11. What I would do on day one

My recommendation is to accomplish these five things during your first development session.

- [ ] Download and extract the Codex starter kit.
- [ ] Initialize the private Git repository.
- [ ] Open the repository in Codex.
- [ ] Run the F01.1 host feasibility investigation.
- [ ] Begin the F03.1 portable architecture contracts independently.

**The first major milestone should be a working SSMS extension shell and a separately testable C# analysis engine.** Once those foundations are established, the remaining backlog provides a structured path for Codex to build the product incrementally.

I verified that the starter kit contains all 35 Phase 1 requirements, 48 work-item cards and 238 technical tasks, with consistent dependency references. Native SSMS compatibility and application builds remain to be tested on Windows.

[Download the Codex Starter Kit](sandbox:/workspace/output/SSMS-Codex-Starter.zip)
