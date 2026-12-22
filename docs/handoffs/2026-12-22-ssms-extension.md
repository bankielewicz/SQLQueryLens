# Work record: SSMS extension research, host probe and plugin

This is preparation for F01.1, which stays open. Nothing has been installed or loaded in SSMS.

| Field | Recorded value |
| --- | --- |
| Time and role | 2026-12-22 13:48 UTC. Claude Code, SSMS client, at the project owner's request. |
| Trace | F01.1 → F01 enabler → sprint 1, R1 |
| Baseline | Git commit `28650f2` |
| Result | [SHA-256 inventory](2026-12-22-ssms-extension.sha256) of the files changed for this work |
| Environment | Windows 11 build 26300, .NET SDK 11.0.101, PowerShell 7.6.11, Blender 5.3.1. SSMS 22.13.0 is installed and was not started. |
| Reviewer | Four separate AI agents. Three reviewed the plugin, guide and probe. One of them also reviewed the new install script, and the fourth reviewed the mockup skill. They have not seen the last fixes. No human review yet. |

## What was made

- [A sourced guide](../ssms-extension.md) to building, installing and testing an extension for SSMS 22. Each statement is marked as Microsoft, in use, reported or tested here.
- [A host probe](../../spikes/host-probe/README.md): a small extension with one pane and two commands, a script that runs the install test step by step, and a script that lists the SSMS state before and after.
- [A Claude Code plugin](../../.claude/skills/ssms-extension/README.md) with two skills. `develop` guides extension work. `mockup` guides the Blender mockups. The owner asked whether Blender belongs in the plugin. It does for mockups, but the real pane is WPF and cannot be made in Blender.

The owner also asked for a design brief, `ADD.md`, at the top of `CLAUDE.md` and `AGENTS.md`. It stays on the owner's PC because Git ignores it, so a fresh copy of the repository has the reference but not the file. `.worktreeinclude` makes Claude Code copy it into each worktree that it creates. A worktree made with `git worktree add` needs a copy by hand.

## Checks

| Check | Result |
| --- | --- |
| Probe builds, and the package check accepts it | PASS, no warnings |
| Package check on 36 good and faulty packages | PASS |
| Install script against a stand-in for SSMS and its installer | PASS, 25 cases, including a failed, slow, unfinished, repeated or misplaced install |
| Install script on the real PC with `-WhatIf` | PASS. It found SSMS and showed the expected commands. The same lookup also found a real extension that is already installed. |
| State list taken twice with SSMS closed | PASS. No differences. |
| Wording of 42 cited pages and files | PASS. One more was read by hand, because the checking tool drops comments. |
| `claude plugin validate --strict` | PASS |
| Ten fresh Claude sessions with read-only tools, in two runs | PASS. Seven extension or mockup questions loaded the right skill. Three unrelated ones loaded none. The first version of the plugin loaded in only one of three relevant sessions. |
| Mockup command rendered to another folder | PASS. The image was identical to the one in the project. |
| Plugin and brief in new worktrees | PASS. A worktree of this branch had both skills. A worktree that Claude Code created also received `ADD.md`. |
| Backlog consistency and local links | PASS. Not product evidence. |
| Core and worker tests | PASS. 133 passed, 0 failed. `src` and `tests` are unchanged. |
| Install, load, docking, selection, theme or removal in SSMS | NOT_RUN |

## Review findings

| Problem | Fix |
| --- | --- |
| A failed safety check did not stop the pasted install commands, and PowerShell did not wait for the installer. | `Test-HostProbe.ps1` runs each step, waits, and stops at the first problem. |
| The test uses the owner's Windows account, but host evidence asks for a disposable profile or VM. | All documents now say that this test does not replace that check. |
| The state list left out roaming files, shared folders and the registry. | They are included. The everyday SSMS is now started only after the comparison. |
| The package check missed names with an encoded space, a missing library, an all-users install and some SSMS libraries. It rejected valid single versions and backslash paths. | Fixed, with a case for each. |
| A second install attempt replaced the starting list, `Remove` could stop before the comparison, and empty folders were not listed. | Fixed, with a case for each. |
| The mockup skill left out the part that draws state screens and did not warn about misspelled image names. | Added. |
| The skill gave the wrong likely cause for a worker fault and stated reported facts as certain. | Corrected. |

## Open items

1. **The owner must approve the first install.** The test and its checks are in the [probe instructions](../../spikes/host-probe/README.md#test).
2. **F01.1 still needs a disposable Windows profile or VM**, even if that test passes.
3. **Decisions** about the right-click menu, the three-byte marker, signing and distribution are in the [guide](../ssms-extension.md#decisions-needed).
4. The separate SSMS profile method comes from other projects. Microsoft does not document it for SSMS.
5. The two sibling projects named in host evidence were not found on this PC, so F01.2 cannot reuse their shell yet.

**Next task:** the install test, once approved. F03.4 does not depend on it.

Nothing in this record was committed, pushed, installed or published when it was written, and no SQL Server was used.
