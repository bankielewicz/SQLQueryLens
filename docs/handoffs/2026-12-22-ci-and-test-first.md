# Work record: CI workflows, coverage floor and test-first rules

This supports F04.1 and F04.2. It completes neither, because nothing here has run on GitHub and no package is built.

| Field | Recorded value |
| --- | --- |
| Time and role | 2026-12-22 14:38 UTC. Claude Code, platform and test, at the project owner's request. |
| Trace | F04.1 and F04.2 → F04 enabler → sprint 1, R1 |
| Baseline | Git commit `6c4acd5`, branch `ci-coverage-tdd` |
| Result | [SHA-256 inventory](2026-12-22-ci-and-test-first.sha256) of the changed files |
| Environment | Windows 11 build 26300, .NET SDK 10.0.405 for the workflow's steps and 11.0.101 otherwise, dotnet-coverage 18.12.0 |
| Reviewer | A separate AI agent that did not write the change. No human review yet. |

## What was made

- [A list of GitHub workflows](../ci-workflows.md) to adopt, in order, with sources and what each one waits for.
- [The first workflow](../../.github/workflows/ci.yml). It builds, tests, checks coverage and formatting, and checks the backlog.
- [A coverage check](../../tools/check_coverage.py) that requires 90% of branches in each project in `src`, with [its tests](../../tools/test_check_coverage.py). The owner asked for a floor without naming a number, and confirmed the proposed 90% the same day.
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

Of the other two tests in the first review, one confirms that build output is ignored. The other covers a report left from an earlier run. The code already handled that, so the test was proved by removing the protection in a copy.

The workflow file had no failing test first. Its commands were run instead. The tests of the package check and install script cover tools that already existed, so planted faults took the place of a failing test.

## Checks

| Check | Result |
| --- | --- |
| Core and worker tests | PASS. 133 passed, 0 failed. `src` and `tests` are unchanged. |
| Branch coverage with SDK 10.0.405 | PASS. Core 93.89% (169 of 180), worker 92.86% (65 of 70). |
| Tests of the coverage check | PASS, 26 tests |
| Tests of the package check | PASS, 12 tests. They caught all 11 faults planted in copies. |
| Tests of the install script with stand-ins | PASS, 32 cases. They caught all 5 planted faults, including an install without the separate profile. |
| Coverage check on copies with a planted fault | PASS. It failed for low coverage, a project without tests and a failing test. |
| The workflow's commands, in order, in a fresh copy | PASS |
| Formatting, backlog consistency and local links | PASS |
| Three fresh Claude sessions with read-only tools | PASS. For two code changes, the plan had a failing test or a written SSMS check first and a separate review at the end. A typing error in a document skipped both. One session applied the coverage floor to `spikes`, so the rule now names what it covers. That last wording was not tried again. |
| The workflow on GitHub | NOT_RUN. Expected: **Build, test and coverage** passes on the pull request, and fails on one with a failing test. |
| Workflow syntax | NOT_RUN. No tool has parsed the workflow file as YAML. Claude Code's permission check blocked the command that included actionlint. The first run on GitHub is the first check. |
| Linux | NOT_RUN, for the same reason. The workflow uses Windows only. |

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

One agent did every review. After the first, it mostly checked fixes that it had proposed. It did not check the run on GitHub, Python 3.12 or the workflow syntax. Its last two reviews found nothing.

## Open items

1. After the first run on GitHub, add the check to the ruleset on `main`. Until then a failing run does not block a merge.
2. The SSMS extension will be a .NET Framework project, which this check cannot measure. The owner decides how to treat it before its code goes into `src`.
3. The package check rejects a probe that was built under `C:\Users`, because the library contains the folder's path. Add a `PathMap` setting before workflow 2.
4. `dotnet list package --vulnerable` fails for the probe, because it cannot find `Microsoft.VsSDK.targets`, and the probe turns off the audit during restore. Its packages need another vulnerability check.
5. F04.1 still has to pin the SDK for everyone. Only the workflow pins it now.

The owner approved the commit, the push and the pull request on 2026-12-22.

**Next task:** the first run on GitHub. After that, workflow 2 in the list, the extension package.
