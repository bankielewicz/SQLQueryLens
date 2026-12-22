---
name: record-handoff
description: "Use for an SSMS Query Analyzer task handoff, decision record, backlog update proposal, pull request summary or authorized Git closeout after implementation and review."
---

# Preserve the work and its provenance

Read applicable project instructions, the requested task card, changed files, latest test results and review outcomes. Identify the actual target revision and whether the working tree is dirty. For an uncommitted change, record the base revision plus a redacted changed-file inventory and file digests where useful. A commit alone does not identify local edits. Do not invent timestamps or use machine-specific paths when relative references work.

Use [the record format](references/handoff.md) for a concise, self-contained handoff. Fill known fields only. Distinguish observed results from proposals and unresolved approvals. Record reviewer independence, test failures and skipped checks, implementation trade-offs and risks. Keep originals private. Exclude secrets, personal identifiers, raw statements and connection information.

- For a summary request return the record in chat. When saving is requested or already part of the project's instructions, follow the project convention or create a versioned Markdown entry under docs/handoffs/. Never silently overwrite another record. Include relative evidence references and the exact task ID.
- Reconcile each completed criterion with the current revision. Keep untested, partial or ambiguous items open. A task alone never closes its parent or PRD requirement. Preserve the original CSV baseline. Use a separate status log or a requested tracker. After a new commit or merge, record the resulting revision and what needs revalidation.
- For a local Git commit specifically authorized by the user, inspect branch and staged changes, isolate intended files, preserve unrelated work and check the result. Separate commit, push, pull request, merge, external tracker writes, publication and release decisions. Carry out only the authorized subset. For a requested merge verify target, source revision, approvals, required checks and conflicts first. Never evade protections or silently resolve a material conflict.
- Finish with the exact status, record location, actual Git or tracker result, unresolved items and one next task whose prerequisites are evidenced. If readiness is unknown state what would establish it. Do not claim persistence if the output was only in the conversation.
