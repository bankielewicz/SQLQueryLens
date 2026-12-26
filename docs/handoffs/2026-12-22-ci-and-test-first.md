# Work record: CI workflows, coverage floor and test-first rules

This supports F04.1 and F04.2. It completes neither, because the SDK is pinned only in the workflow and no package is built.

| Field | Recorded value |
| --- | --- |
| Time and role | 2026-12-22, started 14:38 UTC, 2026-12-24 for the later reviews, and 2026-12-25 for the setting on `main`. Claude Code, platform and test, at the project owner's request. |
| Trace | F04.1 and F04.2 → F04 enabler → sprint 1, R1 |
| Baseline | Git commit `6c4acd5`, branch `ci-coverage-tdd` |
| Result | [SHA-256 inventory](2026-12-22-ci-and-test-first.sha256) of the changed files |
| Environment | Windows 11 build 26300, .NET SDK 10.0.405 for the workflow's steps and 11.0.101 otherwise, dotnet-coverage 18.12.0. On 24 December also Python 3.12.10 for the workflow's steps and 3.15.2 otherwise |
| Reviewer | Separate AI agents that did not write the change. No human review yet. |

## What was made

- [A list of GitHub workflows](../ci-workflows.md) to adopt, in order, with sources and what each one waits for.
- [The first workflow](../../.github/workflows/ci.yml). It builds, tests, checks coverage and formatting, and checks the backlog.
- [A coverage check](../../tools/check_coverage.py) that requires 90% of branches in each project in `src`, with [its tests](../../tools/test_check_coverage.py). The owner asked for a floor without naming a number, and confirmed the proposed 90% the same day.
- [A formatting check](../../tools/check_format.py) that finds every project in `src` and `tests`, with [its tests](../../tools/test_check_format.py).
- [Tests of the extension package check](../../tools/test_check_vsix.py) and [of the install script](../../tools/Test-InstallScript.ps1). They existed only in a temporary folder before. They now need no built package and no SSMS.
- [Tests of what the workflow relies on](../../tools/test_workflow.py), added on 24 December: a failed check ends with an exit code, and the workflow and both rule files name the same five checks.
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

## Checks on 22 December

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

## Later reviews, 24 December 2026

### Second review of pull request 2

The owner passed on a review of commit `5e67698` by a session that had not seen this work. It confirmed 11 findings and one older fault, and advised merging after fixes. All 12 are settled: 11 with changes to the files, and PR2-08 with a setting on `main` that the owner approved on 25 December.

| Finding | Fix | Seen before the fix |
| --- | --- | --- |
| **PR2-01.** A second project in `tests` never ran, and nothing said so. | The coverage check stops and names the project. | `test_a_project_in_tests_that_is_not_run_fails`: `AssertionError: 1 != 0` |
| **PR2-02.** Attributes such as `ExcludeFromCodeCoverage` hid untested code from the floor. | The check gives the tool its own settings. | `test_an_attribute_or_a_folder_name_cannot_hide_code`: `'One covers 2 of 10 branches' not found in 'One: 2 of 2 branches, 100.00%…'` |
| **PR2-03.** Several checks could stop failing without a test noticing. | Tests of the exit codes, the build configuration, the formatting command and the `--project` option. | Planted faults |
| **PR2-04.** The rules did not fit a refactoring, a version update or a test of existing code. | They cover every code change and say what replaces the failing test. | Three fresh sessions |
| **PR2-05.** The install-script test missed safety checks that had been removed. | 22 new cases. | Planted faults |
| **PR2-06.** `AGENTS.md` left out three of the five checks. | It lists all five. A test compares both rule files with the workflow. | `test_the_rules_name_every_check`: `Lists differ: [] != ['py -3 -m unittest discover -s tools', …]` |
| **PR2-07.** The extension skill went straight to editing code. | The test comes first, and the separate review before any SSMS test or commit. | No test. It is a document. |
| **PR2-08.** Two pull requests that each pass can still break `main` together. | `main` now requires a pull request to be up to date before merging. The workflow list says so. | The live setting, read on 24 December: off |
| **PR2-09.** In a folder such as `é`, the coverage check misread MSBuild's answer before Python 3.15. | It reads UTF-8. | `test_a_folder_name_outside_ascii_works`: `Tuples differ: (0, '') != (1, 'FAIL The TargetPath of…'` |
| **PR2-10.** A program that outlived the tests ended the check in a traceback. | The result counts. The locked files stay in the temporary folder. | `test_a_process_that_outlives_the_tests_does_not_hide_the_result`: `PermissionError: [WinError 32]` |
| **PR2-11.** Files that start with `<auto-generated/>` skipped the formatting check. | They are checked. | `test_exactly_our_own_files_are_checked`: `Items in the first set but not the second: 'OwnTest.cs' 'Own.cs'` |
| **PRE-1.** The install script stopped on an account that had never started SSMS. | A missing folder means that there are no profiles. | `an account without SSMS profiles works`: `Cannot find path` |

The fix for PR2-02 goes further than the review asked. The coverage tool also leaves out folders with certain names, such as `ExternalApis`, and it ignores a settings file that does not exist. The test therefore builds a small project and runs the real tool.

### Third review, of those fixes

Another agent, which had written none of them, confirmed all 12. It found one mistake in the fix for PR2-11 and four gaps:

| Finding | Fix | Seen before the fix |
| --- | --- | --- |
| **PR3-01.** The formatting check now also rejected files that the build writes into `obj` and files from NuGet packages. A correct WPF project could not pass. | It checks the files in `src` and `tests` without `obj`. | `test_exactly_our_own_files_are_checked`: `Items in the second set but not the first: 'Built.g.cs' 'Package.cs'` |
| **PR3-02.** The backlog check and the install-script test could stop failing without a test noticing. | One test breaks a card in a copy and expects exit code 1. Another reads the last line of the script. | Planted faults |
| **PR3-03.** Six protections in the probe's scripts had no test. | Three new cases and three extended ones. | Planted faults |
| **PR3-04.** Every session has to run a check that needs SSMS closed. The rules did not say who closes it. | Only the user does. If SSMS stays open, the check counts as NOT_RUN. | No test. It is a document. |
| **PR3-05.** Read literally, one corrected word in a document needed all five checks. | Two are enough for a change that is exempt from the test-first rule. | No test. It is a document. |

It also made smaller remarks. Tests now notice when a step disappears from the workflow, when the settings of the coverage check exempt something, and when a project hides inside the folder of the test project. The workflow list says that code after `#line hidden` does not count. One remark is left as open item 6.

An earlier stand-in test for PR2-11 looked only for the name of the option in the command. The new one runs the real tool and covers more, so it replaced the old one.

### Fourth review, of the fixes after the third

Another agent, which had written none of this, confirmed the earlier fixes. It found four problems, all in what the third round had added:

| Finding | Fix | Seen before the fix |
| --- | --- | --- |
| **PR4-01.** The new case with an unreadable folder would probably have failed on GitHub and blocked every pull request. It took away the permission to list the folder. GitHub starts the test as an administrator from Git Bash, which can ignore permissions. | The test holds the folder open instead. No permission overrides that. | In a copy where the missing permission has no effect: `FAIL an unreadable file and folder are reported`. Seeing the real cause needs an administrator account. |
| **PR4-02.** The case for the registry noticed only that two keys differ. | It compares one key with the exact hash of its values. | Three planted faults |
| **PR4-03.** This record claimed 16 passed runs on a busy PC without a log. It left out that an earlier review had seen worker tests fail on one. | Corrected below, with new runs. | No test. It is a document. |
| **PR4-04.** Nothing noticed a workflow step that cannot fail or never runs, or a command that is missing from the list in a rule file. | The test accepts only steps with a name and the exact command. It reads only the lists in the rule files. | 15 planted faults. The new test notices 13. The other two, a renamed job and a missing `pull_request` trigger, block every merge on GitHub by themselves. |

`tools/Test-InstallScript.ps1` now needs PowerShell 7.5 or later, because older versions cannot hold a folder open this way. This PC and GitHub have 7.6.11.

### Fifth review, of the fixes after the fourth

Another agent checked only those changes. It confirmed the fixes for PR4-01 to PR4-03 and found six smaller points:

| Finding | Fix | Seen before the fix |
| --- | --- | --- |
| **PR5-01.** The stricter workflow test overlooked a new check whose step has another option, which the older test had noticed. It also overlooked an option after an empty line. | It ignores comments and empty lines, and accepts only commands that it knows. | 12 planted faults |
| **PR5-02.** This record left out two unnoticed faults and four unfinished runs. | Added above and below. | No test. It is a document. |
| **PR5-03.** If another program had the folder open at that moment, the install-script test stopped and left a temporary file behind. | It cleans up in that case too. | One leftover file in a copy with such a program |
| **PR5-04.** Since the fix for PR4-01, nothing notices a script that reports a folder in use but hides one without permission. | Accepted. A test for it would probably fail on GitHub, see PR4-01. | One planted fault |
| **PR5-05.** The workflow test does not notice an option on the step that selects the SDK, a default `shell` that hides exit codes, or a command on the line below `run:`. | Accepted. `docs/ci-workflows.md` tells every reviewer to look at changes to the workflow. | Planted faults |
| **PR5-06.** This record counted two planted faults twice and gave an inexact reason for PR5-04. | Corrected. | No test. It is a document. |

The last two came from its check of the fixes for the first four. Its verdict on the whole: ready to merge.

### Checks after the fixes

| Check | Result |
| --- | --- |
| Every step of the workflow in a fresh copy, with SDK 10.0.405 and Python 3.12.10 | PASS. 63 tests of the tools, 57 cases for the probe's scripts, 133 Core and worker tests, Core 93.89% (169 of 180), worker 92.86% (65 of 70), formatting and backlog. |
| Coverage check with the real tool, one planted problem in each copy | PASS. It failed for two attributes, a folder named `ExternalApis`, a second test project and a crash. It passed for a folder named `café` and for a program that outlives the tests. The committed version ended in a traceback there. |
| Formatting check with the real tool on 14 projects, 6 of them also with SDK 11.0.101 | PASS. It accepted real WPF projects, a project with the test SDK and this project, also after a build. It named every badly formatted file in `src` and `tests`, also in a folder with brackets and accents and when started from another folder. |
| Faults planted in copies | The tests noticed 219 of 226. Six of the others are in the coverage check. They stop it with a clear error or only change a message. The seventh is PR5-04. |
| Dry run of the install script with the real SSMS 22.13 | PASS for `-Step Install -WhatIf` and `-Step Remove -WhatIf`. They named the test profile. The SSMS profile folder was the same before and after. |
| Fresh Claude sessions that only read | PASS. Five sessions planned a task from the rules alone: a refactoring, a version update, a test for existing code, a tool change while SSMS is open, and a typing error in a document. The last two had to guess how to make the scratch copy and whether a document needs one. The rules now say both. |
| The workflow on GitHub | PASS for commit `5e67698` in [run 51180655468](https://github.com/bankielewicz/SQLQueryLens/actions/runs/51180655468), and for commit `3dbc4f3`, which has these fixes, in [run 51884447465](https://github.com/bankielewicz/SQLQueryLens/actions/runs/51884447465). The second log shows 63 tests of the tools and 57 cases for the probe's scripts, none skipped, and the same coverage figures. The tests with the real .NET tools and the cases for the registry and the unreadable folder ran there for the first time. |
| The ruleset on `main` after the change of 25 December | PASS. Read back from GitHub, only the new option differs from before. |
| A failing or outdated pull request on GitHub, actionlint, Linux, anything inside SSMS | NOT_RUN |

Ten worker tests failed once, in a copy with a planted fault. That fault by mistake also started a second program in every worker, which kept its output open. Repeating it gave the same 10 failures, and without the mistake all 133 tests passed.

The worker tests wait at most 10 seconds for an answer, and that can fail correct code when they get almost no processor time. An earlier review saw it in five tests, in one of five runs on one processor of a busy PC. New runs, each held to one processor thread, show when it happens:

- Alone, all 133 tests passed in five runs of 16 to 31 seconds.
- Beside one or two busy programs of the same priority, all 133 passed. That took 3 and 6 minutes, most of it in one test that makes 2,000 round trips to the worker. Four runs beside 3, 10 or 30 such programs were stopped unfinished after 2.5 to 7 minutes.
- Beside one busy program of higher priority, 7 of the first 82 tests failed with `TimeoutException`.

GitHub gives every job its own machine, so this is unlikely there. The limit is unchanged.

## Open items

1. The SSMS extension will be a .NET Framework project, which this check cannot measure. The owner decides how to treat it before its code goes into `src`.
2. The package check rejects a probe that was built under `C:\Users`, because the library contains the folder's path. Add a `PathMap` setting before workflow 2.
3. `dotnet list package --vulnerable` fails for the probe, because it cannot find `Microsoft.VsSDK.targets`, and the probe turns off the audit during restore. Its packages need another vulnerability check.
4. F04.1 still has to pin the SDK for everyone. Only the workflow pins it now.
5. Settled on 25 December: `main` requires pull requests to be up to date before merging (PR2-08).
6. The coverage check rejects every second project in `tests`, also a library that the test program uses. Change that when someone needs one.
7. A checked-in file that a designer writes, such as `Resources.Designer.cs`, now fails the formatting check, because it counts as our own. None exists today. The owner decides when the first one appears.
8. If the required check ever fails on GitHub with `TimeoutException`, look at the 10-second limit first. The owner decides whether to raise it.

On 2026-12-22 the owner approved the pull request, the fixes after its first review and the rule that `main` requires the check. The rule is active.

On 2026-12-25 the owner approved the commit of the later fixes, their push to pull request 2 and the new setting on `main`. The merge needs its own approval.

**Next task:** merge pull request 2 once the owner approves. After that, workflow 2 in the list, the extension package.
