---
name: verify-acceptance
description: "Use to assess SSMS Query Analyzer task, story, PRD, sprint or pilot acceptance evidence, run authorized tests and identify unmet release gates. This skill evaluates evidence and never grants human approval."
---

# Qualify the correct scope

Identify the requested ID, checkout, target revision or candidate SHA-256 and test environment. Read applicable AGENTS.md, the exact task card, its PRD source test and the available test outputs. Use [the reference matrix](references/checks.csv) for the Phase 1 source requirements, scenarios and release gates if needed. Prefer a newer approved project baseline, naming differences. Do not count templates, estimates or a planning consistency check as product evidence.

- Task scope requires its stated deliverable, applicable tests and dependency evidence. A child does not prove all siblings.
- A story or enabler requires all its relevant task evidence and the parent acceptance test. A requirement additionally needs the source test and all its linked stories. UX-01 needs U03 and U09. PLN-01 needs U11 and U16. UX-06 needs U26 and U34.
- Run relevant authorized, safe local tests when appropriate. Do not install into the real user profile, run untrusted SQL or open a production connection. SQL benchmarks require an approved isolated test target. Preserve evidence of denied access, timeouts and unrun checks. Collect actual commands, target, fixture version, build and outcomes. Redact sensitive values. Claims about SSMS must identify the exact Windows build, installation and observations.
- Report each criterion as pass, fail, blocked, unrun or inconclusive. Flag mismatched revisions, stale findings or missing artifacts. Cite evidence for each pass. For performance tests retain sample counts, failures, setup and measurement units. Never reconstruct a percentile from interval means.

## Full pilot only

Check all 35 P1 requirements plus QA-01 through QA-04 and REL-01 through REL-05. The repeat checks cover offline selection, cache accounting, unsafe or inequivalent benchmarks, and sensitive exports. Check F07, F08 and F09 before F10. Confirm candidate identity, signing, rollback and recorded human approvals. Any silent execution, disclosed secret, cross-target evidence, false equivalence pass, missing decision or invalidated test means hold. Recommend review when evidence is complete. Never automatically approve or publish.

If a user supplies a release evidence CSV, the optional [read-only checker](scripts/check_evidence.py) uses Python 3.9+ with no network. Run python3 SCRIPT EVIDENCE.csv --candidate SHA256. See [template](references/evidence-template.csv). Use py -3 on Windows. With no runtime, check the same fields manually. A checker pass means structural completeness only. Inspect underlying artifacts and identities independently. No evidence file is required for ordinary task reviews. If asked for a file, create a new copy in the authorized workspace and preserve prior evidence.

Return scope, decision, criterion-by-criterion results, exact missing proof, owner and smallest retest. No status writes unless requested.
