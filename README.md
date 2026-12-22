# Query Analyzer for SSMS

Query Analyzer will help you prove that a SQL rewrite is both correct and faster, without leaving SSMS.

Phase 1 has [portable evidence contracts](docs/evidence-contracts.md), a [background worker](docs/worker-protocol.md) that can negotiate, batch and cancel but has no real operations yet, and a [host assessment](docs/host-evidence.md). Building the SSMS extension was approved on 21 December 2026. The next steps are to confirm the installation route on a disposable Windows profile, then build the prototype. There is no working extension or qualified package yet. Microsoft [does not support third-party extensions](https://learn.microsoft.com/en-us/ssms/faq#are-extensions-supported-in-ssms), so this project must qualify each SSMS build itself.

![Draft MVP review pane with simulated data](docs/figures/mvp-review-light.png)

*Draft mockup with simulated data. This is not a working extension.*

## Release plan

| Release | What it does | Sprints |
| --- | --- | --- |
| R1 Offline MVP | Explains a problem from selected SQL and a saved or pasted plan. It opens no connection. | 1–6 |
| R2 Verified rewrites | Accepts a rewrite only when results match and it runs faster. | 2–7 |
| R3 Live evidence and pilot | Adds live requests, Query Store, plan cache, BI review, saved cases and exports. | 6–12 |

See the [roadmap](docs/PRD.md#release-sequence-and-resourcing), [work cards](backlog/index.md) and [decision record](docs/handoffs/2026-12-21-mvp-rescope.md).

Use SSMS Project Workflow for development. The [project plugin](docs/05-plugin/release.json) provides Codex skills. It does not register anything in SSMS. The [local CLI guide](docs/05-plugin/SSMS-Codex-CLI-1.0.0/INSTALL.md) covers setup if the private plugin is unavailable. See [dated work records](docs/handoffs/) for the implementation history.

## Run the portable checks

From this directory with a .NET 10 SDK, build Core and the worker, then run the synthetic contract and worker tests. The worker tests start local processes. No database, SSMS installation or third-party package is needed.

```sh
dotnet build tests/QueryAnalyzer.Core.Tests -c Release -warnaserror
dotnet run --project tests/QueryAnalyzer.Core.Tests -c Release --no-build
```

The test project is a console executable. Use the run command and check its exit code. A successful build alone does not run the tests.

## First session with the original starter

These bootstrap steps apply to a fresh extraction of the [archived planning starter](docs/04-starter/SSMS-Codex-Starter.zip). For ongoing work, start from the latest handoff and check the actual files before making changes.

1. Extract this folder and open the folder containing `AGENTS.md` as your Codex project. If you already have a repository, merge the instructions with your existing guidance. Keep this project private until you decide what to share.
2. For a new folder, optionally make the planning baseline your first Git commit. From the extracted root, run the following in PowerShell or a shell with Git installed and your author identity configured.

```powershell
git init -b main
git add -- .gitignore AGENTS.md README.md backlog docs prompts tools
git commit -m "Baseline the SSMS analyzer requirements and Phase 1 backlog"
git switch -c spike/f01-host-feasibility
```

3. Start Codex in this folder. If using the [Codex CLI](https://developers.openai.com/codex/cli/), run `codex` and follow the sign-in prompt. For local Windows work, use a disposable Windows user profile or VM that actually has the target SSMS build. A connected private Git repository is an option for cloud work.
4. Paste the first prompt from [prompts/first-session.md](prompts/first-session.md). A Linux-only session can start with the portable F03.1 prompt below it. Keep simultaneous changes in separate branches and working directories.
5. Review the diff, requested evidence and tests. If using the CLI, `codex review --uncommitted` can review pending changes. Confirm that new files are included in the diff or listed by `git status --short`. Resolve important findings before committing.

## What to decide first

The build is approved. SSMS 22 is still a candidate, not a certified target. Decide in F01.2 where the host shell shared with the Studio project lives, and whether the two products ship in one VSIX or two. Choose a disposable test profile before installing anything. Settle signing and distribution before F01.5. Record positives, negatives and unknowns in [the host evidence record](docs/host-evidence.md).

## Work in small changes

| Starting point | Work | Proof |
| --- | --- | --- |
| [F01.1](backlog/items/F01.md) | Confirm registration, signing requirements and usable commands on a disposable profile. The support status is already recorded | Exact versions, working registration route, signing requirements and disclosed support limit |
| [F01.2–F01.5](backlog/items/F01.md) | Build the shared shell and minimum pane | Loads, docks, can receive a synthetic selection or explicit paste, cancels, reopens and cleanly uninstalls |
| [F03.4 and F03.5](backlog/items/F03.md) | Prepare zero, unknown, partial and stale payloads, then validate the contract. F03.1 to F03.3 are done | Round trips pass, and an incompatible schema or a different local user is rejected |
| [F04](backlog/items/F04.md) | Pin tooling and establish the private build | Rebuild a known revision, run tests and record artifacts |
| [F02](backlog/items/F02.md) | Define a disposable SQL lab | Resettable fixtures for the proposed 2019, 2022 and 2025 matrix with restricted identities |
| [U01](backlog/items/U01.md) and [U02](backlog/items/U02.md) | Bound connections and untrusted inputs | Tests for stale targets, invalid certificates, unsafe files and exports |

Schedule these as parallel tracks when staff are available. A solo developer can start with F01.1 and F03.4, then re-estimate. The 12-sprint model assumes four engineers, a QA engineer and additional reviewers.

## First demonstration

Select the second statement in a synthetic batch. The docked pane should show the selected text or an explicitly pasted selection without opening a database connection. Record which interaction was proved. This demonstrates the host path only. Statement parsing, live SQL access and plan rendering have their own backlog items.

## Project map

- [AGENTS.md](AGENTS.md) sets the repository rules Codex should follow.
- [backlog/index.md](backlog/index.md) links 51 focused work cards. Each card shows its release, tasks, dependencies, effort and acceptance evidence.
- [docs/PRD.md](docs/PRD.md) is the maintained product specification, version 1.1. The original 1.0 files are in `docs/02-requirements`. All figures use simulated data.
- [docs/worker-protocol.md](docs/worker-protocol.md) describes how the host and worker talk, with limits, measurements and fixed responses for testing.
- [docs/host-evidence.md](docs/host-evidence.md) separates documented support, workstation inventory and pending Windows checks.
- [docs/ssms-extension.md](docs/ssms-extension.md) explains how to build, install and test an extension for SSMS 22, with sources. [spikes/host-probe](spikes/host-probe/README.md) is a small test extension that builds but has not been loaded in SSMS.
- [.claude/skills/ssms-extension](.claude/skills/ssms-extension/README.md) is a Claude Code plugin that guides work on the extension and its mockups.
- [docs/ci-workflows.md](docs/ci-workflows.md) lists the GitHub workflows to adopt and explains the branch coverage floor. The first, [ci.yml](.github/workflows/ci.yml), is written.
- [docs/diagnostics](docs/diagnostics/README.md) records how Microsoft and SQL Server experts diagnose problems, with sources. Its starting list of edge cases is approved. The rest is research that a DBA still has to [review](docs/diagnostics/review.md).
- [prompts/next-change.md](prompts/next-change.md) gives a reusable implementation request and an independent review request.
- [backlog/source](backlog/source/README.txt) contains the maintained planning CSVs. The original 1.0 CSVs are preserved in `docs/03-phase-1`.
- [docs/figures/source](docs/figures/source/mvp_mockups.py) holds the Blender script and scene for the R1 and R2 mockups.
- [tools/check_plan.py](tools/check_plan.py) checks ID coverage, release order, predecessors, cycles and role capacity using Python 3.9+ and only the standard library. From the project root run `py -3 tools/check_plan.py` on Windows or `python3 tools/check_plan.py` elsewhere.

Suggested layout. Core, Worker and the tests exist. Create the other folders only when there is real code for them.

```text
src/QueryAnalyzer.Host/         thin SSMS adapter on the shared host shell
src/QueryAnalyzer.Core/         portable contracts and analysis
src/QueryAnalyzer.Worker/       local processing and cancellation
src/QueryAnalyzer.SqlServer/    scoped, read-only evidence collectors
tests/                         unit, contract and integration tests
tests/fixtures/                 synthetic inputs only
```

## References

- [Codex project instructions](https://developers.openai.com/codex/guides/agents-md/)
- [Codex CLI](https://developers.openai.com/codex/cli/)
- [Microsoft SSMS release notes](https://learn.microsoft.com/en-us/ssms/release-notes-ssms)

Release notes identify candidate builds. They do not establish a supported third-party API on their own.
