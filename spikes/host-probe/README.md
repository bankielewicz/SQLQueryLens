# Host probe

A small test extension for [F01.1](../../backlog/items/F01.md). It answers one question: does an extension built the standard way install, dock, read a selection and uninstall cleanly on SSMS 22.13.0? It is not the product and contains no analysis.

It adds **Tools > Query Analyzer Host Probe** and a right-click command, **Show Selection in Host Probe**. The pane shows only the text you select or paste. The code has no connection, query execution, file or network access.

**Status, 22 December 2026:** the package builds. It has not been installed or loaded in SSMS.

## Build

```powershell
dotnet build spikes\host-probe\QueryAnalyzer.HostProbe.csproj -c Release
py -3 .claude\skills\ssms-extension\skills\develop\scripts\check_vsix.py spikes\host-probe\bin\Release\net48\QueryAnalyzer.HostProbe.vsix --project spikes\host-probe
```

The second command checks the package contents. On 22 December both `dotnet build` (SDK 11.0.101) and the MSBuild in Visual Studio 2026 created the package. Both ran on a PC with Visual Studio installed, so a build without it is untested.

The result is `spikes\host-probe\bin\Release\net48\QueryAnalyzer.HostProbe.vsix`. Raise the version in `source.extension.vsixmanifest` and the project file before building a package to install over an earlier one, because the installer refuses the same version.

## Test

The test uses a separate SSMS profile named `Exp`, never the everyday one. Other SSMS 22 projects [document this method](https://github.com/BrentOzarULTD/StatisticsParserExtension/blob/HEAD/docs/HOWTOTEST.md), but it has not been tried here. The profile belongs to the same Windows account, so a pass here does not replace the check in a disposable Windows profile or VM that [host evidence](../../docs/host-evidence.md) asks for.

The owner of the PC approves each install. Use made-up SQL and no server connection. Close SSMS, then run these from the repository root in PowerShell 7, one at a time:

```powershell
.\spikes\host-probe\Test-HostProbe.ps1 -Step Install -WhatIf   # shows the commands and changes nothing
.\spikes\host-probe\Test-HostProbe.ps1 -Step Install
.\spikes\host-probe\Test-HostProbe.ps1 -Step Open
```

`Install` records the starting state, opens the installer, refreshes the extension list and confirms that the probe is only in the test profile. It stops at the first problem, and a second try keeps the first starting state. `Open` refreshes the list again and starts SSMS. In the new profile, skip sign-in, settings import and the connection dialog.

Work through the checks below, close SSMS, then run:

```powershell
.\spikes\host-probe\Test-HostProbe.ps1 -Step Remove
```

`Remove` uninstalls the probe and lists every difference outside the test profile, even if the removal failed. Explain each one in the record. If the probe landed outside the test profile, it removes nothing and shows the command that needs the owner's approval. [`Get-SsmsState.ps1`](Get-SsmsState.ps1) makes the lists. They cover the files and folders of all SSMS profiles of the Windows user, extensions for all users, the installer's record of SSMS, and the user's SSMS registry keys. They cover nothing else on the PC. They stay in `%LOCALAPPDATA%\QueryAnalyzerProbe`, because file names can be private.

[`tools/Test-InstallScript.ps1`](../../tools/Test-InstallScript.ps1) tests both scripts with a stand-in for SSMS and its installer, including failed, slow and misplaced installs. Run it after every change to them. With the real SSMS, only `Get-SsmsState.ps1` and the `-WhatIf` form of `Test-HostProbe.ps1` have run.

| Check | Record |
| --- | --- |
| Installer | Products offered, signature line, and whether it asks for administrator rights |
| Start | SSMS starts normally in the separate profile |
| Tools command | The pane opens, and where it docks first |
| Right-click in a query window | Whether the command appears, and in which kinds of window |
| Selection | Only the selected text appears, for one line, several lines and no selection |
| Paste and Clear | Both work without an open query window |
| Docking | Dock, float, tab, close and reopen, with the pane still filled in correctly |
| Theme | Light, dark, one tinted theme and Windows high contrast stay readable. Plain gray in a tinted theme is a color finding, not a docking failure |
| Restart | SSMS restarts normally and the pane stays closed until asked for |
| Removal | The script reports the probe as removed, and each difference outside the test profile is explained |
| Everyday profile | Do this last, because starting SSMS changes the files being compared. Start SSMS normally. It has no probe commands, and its other extensions still work |

If SSMS does not start in the separate profile, close it and run `-Step Remove`. The empty test profile stays on the PC afterwards. Delete it only with the owner's approval.
