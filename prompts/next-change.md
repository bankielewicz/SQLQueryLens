# Reusable requests

## Implement a task

Replace ITEM and TASK with IDs such as U02 and U02.1.

```text
Read AGENTS.md and backlog/items/ITEM.md. Work on TASK only. Verify implementation prerequisites against the actual checkout and list any unmet blockers. Match the task to the relevant PRD acceptance criteria.

Implement the smallest end-to-end change that can be verified independently. Include focused tests, failure paths and any necessary documentation. Avoid unrelated dependencies and broad refactors. Run available checks and review the diff.

Report scope, changed files, exact test commands and outcomes, remaining risks, and the next task that is unblocked. Separate mocked results from real host or SQL Server measurements.
```

## Review separately

```text
Review the pending diff for TASK against its parent card and AGENTS.md. Report findings in severity order with file and line, reproduction steps and a suggested test. Focus on correctness, unsupported SSMS assumptions, UI blocking, missing cancellation, accidental SQL execution, sensitive data exposure and misleading metrics. Identify any acceptance evidence still missing. Do not edit files.
```
