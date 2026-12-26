# GitHub workflows for Query Analyzer

A list to choose from, checked on 22 December 2026. The first workflow is written. The rest are proposals. [F04](../backlog/items/F04.md) is the backlog item for automated builds, and nothing here completes it.

The repository is public, so [standard GitHub-hosted runners are free](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## Written

| Workflow | Runs on | What it does |
| --- | --- | --- |
| **1. CI**, [`ci.yml`](../.github/workflows/ci.yml) | Every pull request and every change on `main` | Builds without warnings, runs the Core and worker tests, requires at least 90% branch coverage in each project in `src`, and checks formatting and the backlog. It stops if `tests` has a project that it does not run. It also tests its own checks, the extension's package check and the install script, with stand-ins instead of SSMS |

Its [first run on GitHub](https://github.com/bankielewicz/SQLQueryLens/actions/runs/51170641951) passed on 22 December 2026, in under two minutes.

## Adopt next

| Workflow | Runs on | What it does | Before adopting |
| --- | --- | --- | --- |
| **2. Extension package** | Pull requests that change the extension | Builds the VSIX on [`windows-2025-vs2026`](https://github.com/actions/runner-images/blob/main/images/windows/Windows2025-VS2026-Readme.md), which includes the extension tools. Runs `check_vsix.py`, records hashes and keeps the package | The build works on a fresh copy. The check then rejects it if the copy is under `C:\Users`, because the library contains the folder's path. Add a `PathMap` setting to the probe first. Supports F04.2 |
| **3. Script analysis** | Pull requests that change scripts | Runs PSScriptAnalyzer to find mistakes in the PowerShell scripts | Nothing. The scripts' own tests already run in CI |
| **4. CodeQL** | Pull requests, `main` and weekly | Looks for security faults in the C# and Python code | [Default setup](https://docs.github.com/en/code-security/code-scanning/enabling-code-scanning/configuring-default-setup-for-code-scanning) needs no file and [no build for C#](https://docs.github.com/en/code-security/reference/code-scanning/codeql/codeql-build-options-and-steps-for-compiled-languages) |
| **5. Dependency review** | Pull requests | Blocks new packages with known vulnerabilities. [Available to public repositories](https://docs.github.com/en/code-security/supply-chain-security/understanding-your-software-supply-chain/about-dependency-review) | Add a Dependabot file for NuGet and action updates with it |
| **6. Workflow check** | Pull requests that change `.github` | Runs actionlint and zizmor to find mistakes and unsafe settings in the workflows | Nothing |
| **7. Nightly** | A schedule | Repeats the tests to catch timing faults, tries the newest .NET SDK, and checks packages and web links | Decide who reads the results |

## Later, or after a trial

| Workflow | What it does | What it waits for |
| --- | --- | --- |
| **8. SSMS install trial** | Installs SSMS on a hosted Windows machine, then installs and removes the extension and compares the state. Each machine is new, so this could supply part of the disposable-machine evidence for F01.1 | A trial, and a check of the SSMS license. The [account is an administrator](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), so it proves nothing about standard users. Docking still needs a person |
| **9. SQL Server tests** | Runs collectors and rewrites against a new SQL Server with made-up data | The first collector or R2. Timing on shared machines is too uneven to prove that a rewrite is faster |
| **10. Release** | Started by hand with an approval. Builds, signs, lists the contents, adds a [build attestation](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) and publishes | F04.3, F06 and the open decision on signing |
| **11. AI review** | Posts a [Claude review](https://github.com/anthropics/claude-code-action) on each pull request | An account key and a budget. It adds to the review that [AGENTS.md](../AGENTS.md) requires and does not replace it |

## Not recommended

- **Our own machine with SSMS as a runner.** GitHub says such runners [should almost never be used for public repositories](https://docs.github.com/en/actions/reference/security/secure-use), because anyone can open a pull request that runs code on them.
- **Mutation testing with Stryker.NET, for now.** It runs [VSTest or Microsoft Test Platform](https://stryker-mutator.io/docs/stryker-net/configuration/) projects, and our tests are a console program.

## Branch coverage

- The floor is **90% of branches in each project in `src`**, not an average. It is one constant in [`tools/check_coverage.py`](../tools/check_coverage.py), and only the project owner lowers it.
- On 22 December, with .NET SDK 10.0.405 as in the workflow, Core had 93.9% (169 of 180) and the worker 92.9% (65 of 70). The newest installed SDK, 11.0.101, counts slightly different branches: 167 of 178 and 67 of 72.
- **An ordinary coverage run leaves the worker out without saying so.** The tests start it with [.NET diagnostics off](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/debugging-profiling), which also turns off the profiler that coverage normally uses. The check measures the files another way, and fails if a project in `src` is missing from the report.
- **Attributes and folder names exempt nothing.** Without settings, the coverage tool leaves out code with `ExcludeFromCodeCoverage` and two debugger attributes, and code in folders with certain names, such as `ExternalApis`. It does not say so. The check turns this off, and a test proves it with the real tool. Only the owner exempts code, with an entry in `SETTINGS` in the same file.
- **What the check cannot see.** Untested code without a branch does not count against the floor. Neither does code after `#line hidden`, or code that only a second target framework compiles, because the tests run one build. A pull request can also change the check or the workflow itself, so look at both in the review.
- The extension will need its own answer. It is a .NET Framework library that runs inside SSMS, so the check will fail for it until the owner decides how to measure it.
- Coverage shows which code ran, not whether a test checked the result.

## Settings that make the checks count

A workflow only reports. Settings on `main` make it block a merge. Since 22 December the ruleset **Default** requires a pull request, with no approvals, and blocks deletion and force pushes. It also requires the check **Build, test and coverage**, so a pull request cannot be merged until that passes. Since 25 December a pull request must also be up to date with `main`.

1. Keep the job's name in `ci.yml` and the name in the ruleset the same. If only one changes, every pull request waits for a check that never reports.
2. Keep the number of approvals at zero while one account does everything. GitHub does not let [authors approve their own pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/approving-a-pull-request-with-required-reviews), so nothing could be merged.
3. Keep **Require branches to be up to date before merging** on. Without it, two pull requests can each pass and still break `main` together, for example when one renames a member and the other uses its old name. The cost is another run whenever `main` has moved: update the branch, then wait for the check.
4. Do not require a workflow that skips some changes by path. A skipped one [stays pending and blocks the merge](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks).

Rules for every workflow: read-only permissions unless a job needs more, actions pinned to a full commit, a time limit, and no `pull_request_target` with code from the pull request.
