---
name: develop
description: This skill should be used when work touches the SSMS (SQL Server Management Studio) side of this repository, including questions and troubleshooting. It covers installing, testing or removing the host probe, "the installer succeeded but the command is missing", "no .vsix was created", adding commands, menus or a docked pane, reading the selected SQL, the query window's connection, starting the worker from SSMS, packaging and signing. It applies to spikes/host-probe, QueryAnalyzer.Host, backlog item F01 and any card that builds part of the pane. Not for backlog edits, SQL Server diagnostics or worker work with no SSMS side.
---

# Develop the SSMS extension

Microsoft has no guide for SSMS 22 extensions, and several mistakes fail without any error. Work from the evidence in this repository, not from memory of Visual Studio extensions.

## Read first

1. `docs/ssms-extension.md`: the design, sources, evidence labels and open decisions. Read it in full before the first change.
2. `docs/host-evidence.md`: what has been observed in SSMS on this project, and what is approved.
3. `spikes/host-probe/`: a small extension that builds. Reuse its project structure with new GUIDs and a new extension ID, and leave out its `ssmsQueryEditor` menu until that decision is made. Its README has the test steps.
4. The backlog card for the task, usually `backlog/items/F01.md`.

These files hold the facts. This skill holds only the working order. If they disagree, the files win.

## Limits

- **Ask before every extension install or removal, and before every SSMS start**, including `/UpdateConfiguration`. Say which PC, Windows account and SSMS profile will change. An offer to test, or an earlier approval, does not count.
- **Use the separate SSMS profile**, `Exp`. For the probe, run `Test-HostProbe.ps1`, which stops at the first problem, instead of typing the commands. It is still the user's own Windows account, not the disposable Windows profile or VM that `docs/host-evidence.md` asks for. Say so when asking, and never record one as the other. Never run `Ssms.exe /Setup`, delete caches or change files in the everyday profile.
- **Close SSMS only through the user.** An open SSMS can hold unsaved queries. Never stop its process.
- **Use documented routes to register.** Use a VSIX and a `.vsct` file. No copied files, registry edits or changes to SSMS's own files.
- **Keep the extension thin.** Commands, pane, selection and worker start only. No SQL connection, credentials or analysis.
- **Do not reference SSMS's own libraries or read its internals** by reflection. Those extensions break in SSMS updates. An undocumented menu ID needs the decision listed in `docs/ssms-extension.md`.
- **Never log or store query text.** Log exception types only.

## Make a change

1. Find each fact the change depends on in `docs/ssms-extension.md` and note its label. Treat **Reported** as a lead to test, not as true.
2. If a fact is missing, look for it in Microsoft documentation, then in the code of a published SSMS 22 extension. Open the page or file itself. Do not rely on a search summary. Check a project's license before copying code.
3. Compare the installed SSMS version with the version in the evidence. After an SSMS update, treat every host observation as untested.
4. If the change adds or alters a screen, run `/ssms-extension:mockup` first.
5. Write the test before the code, as "Test first, then review" in `AGENTS.md` requires. `tools/Test-InstallScript.ps1` tests the probe's install script, and `tools/test_check_vsix.py` tests the package check. For what only SSMS can show, write that check first, with its steps and expected result.
6. Edit the code. Raise the version in both the manifest and the project file if any earlier build was installed.
7. Build with `dotnet build`, as shown in `spikes/host-probe/README.md`.
8. Check the package. A successful build does not prove that a correct package exists:

   ```sh
   py -3 "${CLAUDE_SKILL_DIR}/scripts/check_vsix.py" path/to/extension.vsix --project path/to/project/folder
   ```

9. Run every check listed under "Verification and handoff" in `AGENTS.md`.
10. Get the separate review that `AGENTS.md` requires, before any SSMS test and before any commit.
11. Dry-run the SSMS test with `Test-HostProbe.ps1 -Step Install -WhatIf`, then ask the user to approve the real one. If the test leads to a change, start again at step 5.

## When something fails

Some of these causes are only **Reported**. Check the label in the guide before relying on one.

| Symptom | Likely cause |
| --- | --- |
| Build succeeds but there is no `.vsix` | `Microsoft.VsSDK.targets` is not imported, or is imported before `Sdk.targets` |
| `VSSDK1311`, missing `Prerequisites` | The manifest needs the `Microsoft.VisualStudio.Component.CoreEditor` prerequisite |
| The installer reports success but no command appears | `Ssms.exe /UpdateConfiguration /RootSuffix Exp` was not run, or SSMS was started without the suffix |
| The new build does not replace the old one | The version was not raised |
| Colors look plain gray in a tinted theme | The pane uses the old color names |
| The installer offers Visual Studio, not SSMS | The wrong `VSIXInstaller.exe` ran. Use the one in SSMS's `Common7\IDE` |
| The right-click command is missing in a query window | It is only on the standard editor menu. Query windows use SSMS's own menu |
| A menu on the menu bar is missing | SSMS 22 hides those. Use the Tools menu |
| The pane is blank after closing and reopening | The hosted control was replaced. Keep one control and change its contents |
| The worker stops at once with `faulted` | The host sent an invalid message. Check "What the host must do" in `docs/worker-protocol.md`. In a test program with a UTF-8 console, suspect the three marker bytes described in the guide |
| The extension fails only after an SSMS update | It uses an SSMS library or an internal interface |

For anything else, read the logs listed under "Testing" in the guide. If SSMS does not start, remove the extension. Logs can hold private paths, so do not copy them into the repository.

## Record what was learned

- Put a new fact in `docs/ssms-extension.md` with its label, link and date. Use **Tested here** only for something run on this project, and name the SSMS version.
- Put host observations in `docs/host-evidence.md`, including failures. A build is not evidence that the extension loads.
- Correct or remove a fact that turns out to be wrong. Do not add a second version beside it.
- Add a row to the table above only for a failure that gives no useful error.
- Follow `AGENTS.md` for the handoff record.
