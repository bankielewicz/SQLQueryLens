# Work record: CI workflows, coverage floor and test-first rules

This supports F04.1 and F04.2. It completes neither, because the SDK is pinned only in the workflow and no package is built.

| Field | Recorded value |
| --- | --- |
| Time and role | 2026-12-22, started 14:38 UTC. Claude Code, platform and test, at the project owner's request. |
| Trace | F04.1 and F04.2 → F04 enabler → sprint 1, R1 |
| Baseline | Git commit `6c4acd5`, branch `ci-coverage-tdd` |
| Result | [SHA-256 inventory](2026-12-22-ci-and-test-first.sha256) of the changed files |
| Environment | Windows 11 build 26300, .NET SDK 10.0.405 for the workflow's steps and 11.0.101 otherwise, dotnet-coverage 18.12.0 |
| Reviewer | Separate AI agents that did not write the change. No human review yet. |

## What was made

- [A list of GitHub workflows](../ci-workflows.md) to adopt, in order, with sources and what each one waits for.
- [The first workflow](../../.github/workflows/ci.yml). It builds, tests, checks coverage and formatting, and checks the backlog.
- [A coverage check](../../tools/check_coverage.py) that requires 90% of branches in each project in `src`, with [its tests](../../tools/test_check_coverage.py). The owner asked for a floor without naming a number, and confirmed the proposed 90% the same day.
- [A formatting check](../../tools/check_format.py) that finds every project in `src` and `tests`, with [its tests](../../tools/test_check_format.py).
- [Tests of the extension package check](../../tools/test_check_vsix.py) and [of the install script](../../tools/Test-InstallScript.ps1). They existed only in a temporary folder before. They now need no built package and no SSMS.
- A section named "Test first, then review" in `AGENTS.md`, with a short Claude Code version in `CLAUDE.md`.

## Tests written first

| Step | Seen before the code | After |
| --- | --- | --- |
| Coverage check, against an empty stub | 11 of 15 failed, for example `test_a_shipped_project_missing_from_the_report_fails` with `AssertionError: 1 != 0` | All passed |
| Build before measuring | Both new tests failed | Both passed |
| First review | 4 of 6 new tests failed with `AssertionError: 1 != 0` | All passed |
| Second review | `test_a_lambda_does_not_hide_behind_code_on_the_same_line` failed with `AssertionError: 1 != 0` | All passed |
| Full path of the temporary folder | `test_the_coverage_tool_gets_the_full_path_of_the_copy` failed with `AssertionError`. A first version passed too early and was replaced. | All 26 passed |
| Review of pull request 2 | 5 new tests failed, for example `test_a_build_for_an_earlier_framework_is_not_measured` with `Lists differ: ['net11.0'] != ['net10.0']` | All 31 passed |
| Review of those fixes | `test_two_projects_with_one_assembly_name_fail` and all 5 tests of the formatting check, against an empty stub, failed, for example with `AssertionError: 1 != 0` | All 37 passed |
| Second review of those fixes | `test_a_project_in_a_language_that_the_tool_skips_fails` failed with `AssertionError: 1 != 0` | All 38 passed |

Of the other two tests in the first review, one confirms that build output is ignored. The other covers a report left from an earlier run. The code already handled that, so the test was proved by removing the protection in a copy.

Three older tests changed with the code. The one for a project without branches used a report with no branch data at all, which must now fail, so it has a second project. The one for "no projects" now goes through the whole command. The one for "builds first" ignores the new questions to MSBuild and still expects one build and then one test run.

The workflow file had no failing test first. Its commands were run instead. The tests of the package check and install script cover tools that already existed, so planted faults took the place of a failing test.

## Checks

| Check | Result |
| --- | --- |
| Core and worker tests | PASS. 133 passed, 0 failed. `src` and `tests` are unchanged. |
| Branch coverage with SDK 10.0.405 | PASS. Core 93.89% (169 of 180), worker 92.86% (65 of 70). |
| Tests of the coverage check | PASS, 32 tests |
| Tests of the formatting check | PASS, 6 tests |
| Tests of the package check | PASS, 12 tests. They caught all 11 faults planted in copies. |
| Tests of the install script with stand-ins | PASS, 32 cases. They caught all 5 planted faults, including an install without the separate profile. |
| Coverage check on copies with a planted fault | PASS. It failed for low coverage, a project without tests, a failing test, and a compiler warning after an ordinary build. |
| Coverage check on copies with another framework or assembly name | PASS. It measured the new `net11.0` build beside an old `net10.0` one, and a project with its own assembly name. |
| Formatting check on copies with planted faults | PASS. It failed for code inside `#if NET`, for a new project in a deeper folder and for the test project. |
| SDK step with a committed `global.json` | PASS. A file that selects .NET 10 was used and not changed. The step stopped for one without an SDK version and for a version that is not installed. |
| The workflow's commands, in order, in a fresh copy | PASS |
| Formatting, backlog consistency and local links | PASS |
| Three fresh Claude sessions with read-only tools | PASS. For two code changes, the plan had a failing test or a written SSMS check first and a separate review at the end. A typing error in a document skipped both. One session applied the coverage floor to `spikes`, so the rule now names what it covers. That last wording was not tried again. |
| The workflow on GitHub | PASS for commit `cd7e801` in [run 51170641951](https://github.com/bankielewicz/SQLQueryLens/actions/runs/51170641951), with the same coverage figures. NOT_RUN for the later fixes when this was written. Pull request 2 shows their result. A failing pull request has not been tried on GitHub. |
| Workflow syntax | GitHub accepted and ran the file as of `cd7e801`. The later edits are NOT_RUN. actionlint has not been run, because Claude Code's permission check blocked the command that included it. |
| Linux | NOT_RUN, because the same command was blocked. The workflow uses Windows only. |

## Review findings

| Problem | Fix |
| --- | --- |
| The coverage check missed projects in deeper folders and in other languages. | It finds them at any depth. |
| A damaged branch count in the report was read as "no branches" and passed. | The report is rejected. |
| Two files with the same name in one project hid each other's gaps. | They are counted separately. |
| A lambda on the same line as other code hid its own gaps. | The check adds up the report's own class lists, as the tool does. |
| The new rules gave no way forward for workflows and for projects whose coverage cannot be measured, and were unclear about mockup scripts and self-review. | Reworded in both files. |
| The list said that `main` had no protection, but the owner's ruleset now requires a pull request. | Corrected. |
| Coverage figures came from a different SDK than the workflow uses. | Replaced. |
| Quick pushes to `main` could cancel each other's run. | Each push has its own run. |
| Nothing tested the protection against an old report. | A test was added. |
| The install tests did not cover the refusal to run while SSMS is open, and read the real SSMS registry key. | A case was added, and the tests use a key that does not exist. |

One agent did every review before the first commit. After the first, it mostly checked fixes that it had proposed. It did not check the run on GitHub, Python 3.12 or the workflow syntax. Its last two reviews found nothing.

The owner then passed on a review of pull request 2. It had seven findings, and all were confirmed and fixed:

| Problem | Fix |
| --- | --- |
| After an ordinary build, the coverage check did not see compiler warnings, so it passed code that the workflow would reject. | It compiles everything again. |
| The workflow would stop as soon as a `global.json` is committed. | It creates one only when there is none. |
| The workflow list said that nothing had run on GitHub. | Corrected. |
| The coverage check always measured the `net10.0` folder, which could hold an old build after a framework change. | It asks MSBuild where the tests were built. |
| A report without any branch data passed. | It fails. |
| The formatting step listed the projects by hand. | A new tool finds every project in `src` and `tests`. |
| A project with its own assembly name could never pass. | The check asks MSBuild for the name. |

Another agent then reviewed those fixes. It confirmed all seven and found these problems in them, which were fixed too:

| Problem | Fix |
| --- | --- |
| The first version of the formatting fix checked bare folders, which skips code inside `#if`. | It loads each project again. |
| Two projects with the same assembly name hid each other. | The coverage check fails. |
| A committed `global.json` without an SDK version would run the workflow on .NET 11. | The workflow stops unless the SDK is .NET 10. |
| This record claimed GitHub results that the fixes did not have yet, left out one changed test, and its inventory was old. | Corrected. |
| Nothing tested which test program is measured. | A check was added to a test. It failed on a copy with the old fixed name. |

Its second review confirmed these fixes and found nothing that blocks the change. The formatting check passed an F# project without checking it, and now fails. Two sentences were corrected. Two limits stay, and the old command had them too: the check skips code inside `#if` for the Release configuration and for a second target framework. No such code exists today.

## Open items

1. The SSMS extension will be a .NET Framework project, which this check cannot measure. The owner decides how to treat it before its code goes into `src`.
2. The package check rejects a probe that was built under `C:\Users`, because the library contains the folder's path. Add a `PathMap` setting before workflow 2.
3. `dotnet list package --vulnerable` fails for the probe, because it cannot find `Microsoft.VsSDK.targets`, and the probe turns off the audit during restore. Its packages need another vulnerability check.
4. F04.1 still has to pin the SDK for everyone. Only the workflow pins it now.

On 2026-12-22 the owner approved the pull request, these fixes and the rule that `main` requires the check. The rule is active.

**Next task:** merge pull request 2. After that, workflow 2 in the list, the extension package.
