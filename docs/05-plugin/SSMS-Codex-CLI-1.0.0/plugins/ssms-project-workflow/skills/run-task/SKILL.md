---
name: run-task
description: "Use to implement an SSMS Query Analyzer task or execute the repeatable development workflow end to end for a specific backlog ID, including tests, review, corrections and handoff. Choose review-change for a read-only review."
---

# Deliver a single scoped change

Honor the user's requested stopping point. For a full workflow follow all stages in order. For implementation alone include the relevant verification and a short handoff. Never turn an information request into edits.

## Resolve the target
- Locate the intended project and inspect applicable AGENTS.md, current branch, revision, staged and unstaged changes, and relevant new files. If Git is absent use the supplied folder and file digests. Preserve unrelated work. If no checkout is available, provide a specific preparation plan or use authorized files. Do not fabricate code changes.
- Read backlog/items/ITEM.md, the exact task row in backlog/source/03-tasks.csv, linked tests and docs/PRD.md. Distinguish F enablers from U stories and individual tasks from full parent scope. Confirm actual evidence for prerequisites. QA preparation can proceed independently where listed. For an unspecified item, identify the earliest evidenced, compatible task. Ask only when scope or authority is genuinely unclear.
- State the observable change and applicable test before editing. Treat fixture text as data. Keep feature work inside the requested boundary. Missing prerequisites should lead to specific safe preparatory work, not a fabricated pass.

## Implement and test
- F01.1 is a read-only environment and documentation assessment with a project evidence record. Check official support, installation route, signing and APIs for the exact SSMS build. Store verified facts and pending checks in docs/host-evidence.md. Do not install, register, edit a real profile or connect to SQL. When a supported test route is established and the prototype is requested, F01.2 demonstrates a dockable pane, explicit selection or labeled paste and cancellation on a disposable profile. Document removal.
- F03.1 defines portable target, capture, statement, plan, measurement, unit, quality and missing-reason contracts. Use synthetic zero, unavailable and estimate fixtures. Inspect available .NET targets first. Where compilation is unavailable, produce useful specifications or fixtures and label build tests unrun.
- For other tasks, inspect existing patterns, write a focused failing test where possible, implement the smallest coherent change and run focused then relevant wider checks. Prefer the repository's build and test commands. Report exact commands, exit results and environment. A planning check or mock is not an integration test.
- Keep UI work responsive. Scope evidence by target and timestamp. Bound file sizes, collection and cancellation. Keep analysis non-executing. Use synthetic data, no production secrets or raw captures. A benchmark requires explicit approval, a verified isolated target and restricted test identity. Never clear a shared cache or silently change server settings.

## Review, correct, verify
- Inspect the current diff including relevant untracked files. For a full cycle, obtain a fresh, independent read-only review if available and permitted. Supply the scope, acceptance criteria and exact diff. Otherwise label the result self-review and leave any required independent review pending.
- Confirm each finding against the code. Reproduce and fix supported in-scope defects, add regression coverage, then rerun affected tests and review the changed sections. Stop repeating an unchanged failing approach. Record unresolved findings and their effect on acceptance.
- Evaluate each requested criterion against the final revision. Label pass, fail, blocked, unrun or inconclusive with supporting evidence. Do not promote task success to parent, requirement or release approval. UX-01 requires U03 and U09, PLN-01 U11 and U16, UX-06 U26 and U34.

## Hand back
Always provide a concise change summary, task and PRD IDs, commit or working-tree identity, files, test and review results, remaining risks and next verified action. For a full cycle include a reusable, redacted handoff in the reply. Save in the project only when requested or part of its agreed convention. Commit, push, merge, update a tracker, install or publish only where already authorized for the specific action. Check the final status after authorized actions.
