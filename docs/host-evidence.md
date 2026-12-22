# F01 • SSMS host evidence

## Current decision • 21 December 2026

**The build is approved. Finish F01.1, then start F01.2. Hold any release until F01.5 and F11 pass on the exact SSMS build.**

The user approved building a dockable third-party extension even though Microsoft does not support them. Vendor support no longer blocks F01.2. F01.1 is still open because VSIX registration has not been confirmed on a disposable Windows profile with SSMS 22.13.0. The 12 December findings stand, and no host is qualified yet. See the [decision record](handoffs/2026-12-21-mvp-rescope.md).

| Question | Position |
| --- | --- |
| Vendor support | Still none. The [SSMS FAQ](https://learn.microsoft.com/en-us/ssms/faq#are-extensions-supported-in-ssms), rechecked 21 December, says third-party extensions are not supported and are not actively blocked. Microsoft closes feedback about them without investigation. Tell users this project owns support. |
| Registration route | Use the standard VSIX installer and public Visual Studio SDK interfaces only. Target `Microsoft.VisualStudio.Ssms`, amd64, with a bounded version range. No copied files, registry edits or patches to SSMS. |
| Known update risk | Microsoft [reported](https://techcommunity.microsoft.com/t5/sql-server-blog/announcing-database-instructions-and-a-lot-of-fixes-in-sql/ba-p/4494468) in February 2026 that SSMS 22.3 did not work with certain third-party extensions after SqlClient and SMO updates. Keep those libraries out of the host package. |
| Installation | The approval covers building. Installing in a live SSMS profile needs separate approval. Use a disposable Windows profile or VM. |
| First install test | On 22 December the owner offered their own PC for a test of the [host probe](../spikes/host-probe/README.md). It would use a separate SSMS profile in the same Windows account. It would show whether the probe loads and docks, but it would not replace the disposable profile above. **NOT_RUN.** Each install still needs approval. |
| Signing and distribution | Undecided. Settle before F01.5. |

### Recorded host experience

Two sibling projects on this workstation already load panes in SSMS 22. Their records are outside this repository, in folders beside it. They are useful starting points, not evidence for Query Analyzer.

| Source | Observed | Limits |
| --- | --- | --- |
| Studio probe, `../SSMS/spikes/ssms-studio-probe`, 29 October 2026, SSMS 22.11.3 (22.11.12328.437 x64). Report in `../SSMS/docs/specs/ssms-studio/evidence/feasibility/20261029T205035Z`. | Normal VSIX install and removal, docking, resizing, selection capture, worker success, cancellation, timeout and failure, and restart without the probe. | Its own conclusion is inconclusive. Connection state, side effects, busy and start timing, and preservation of shared metadata were not established. One shared extension index changed. |
| `../ssms-agent-job-manager-prototype` | A .NET Framework 4.8 VSIX with a WPF pane. Its qualification notes record an installed 0.2.0 build. | A different product with different access. Not retested here. |

On 22 December neither folder was found beside this repository, so these records could not be rechecked.

The probe manifest accepts only 22.11.x and this workstation has 22.13.0. Repeat the host checks on 22.13.0. Give priority to the gaps above, especially connection state before and after each action.

## Assessment of 12 December 2026

The support hold below was lifted on 21 December. The findings are kept as recorded.

**2026-12-12 UTC · [F01.1](../backlog/items/F01.md) · Hold F01.2 and the SSMS release.**
The [PRD host gate](PRD.md#host-and-platform-support) requires supported docking.
Microsoft [explicitly excludes third-party extensions from support](https://learn.microsoft.com/en-us/ssms/faq#are-extensions-supported-in-ssms).
It also says it does not actively prevent loading. A local load, even if observed,
could not establish vendor support. No prototype, registration, SQL access or
change to a Windows profile took place.

### F01.1 decision and sources

Microsoft documentation checked 2026-12-12. The candidate is the observed
SSMS 22.13.0 Release build. Client lead and product have yet to approve a host.

| Check | Evidence and decision |
| --- | --- |
| Host version | **PASS** for identification. [Release history](https://learn.microsoft.com/en-us/ssms/release-history) and [22.13.0 notes](https://learn.microsoft.com/en-us/ssms/release-notes-22#22130) list the December 8 release, based on Visual Studio 18.13.0. The [servicing policy](https://learn.microsoft.com/en-us/ssms/support-policy) concerns SSMS itself. |
| Supported registration and docking | **FAIL** for the support requirement. The [SSMS 22 FAQ](https://learn.microsoft.com/en-us/ssms/faq#are-extensions-supported-in-ssms) (updated December 2) distinguishes Microsoft components from third-party extensions. The December 8 notes give no exception. No supported third-party dockable window, lifetime API or command registration route was established. |
| Distribution and signing | **BLOCKED**. [Visual Studio Installer](https://learn.microsoft.com/en-us/ssms/install/install) installs SSMS. Its [configuration and signature options](https://learn.microsoft.com/en-us/ssms/install/command-line-parameters) describe installer behavior, without establishing an eligible third-party SSMS package, signer, trust chain, enterprise deployment or removal path. The PRD proposes a signed VSIX only where supported. No unsigned override, file copying or registry workaround. |
| Terms | [SSMS 22 license §6](https://learn.microsoft.com/en-us/legal/sql/ssms/sql-server-management-studio-22-license-terms) bars circumventing technical limits and requires testing for interference during installation, use and removal, including prior versions. No project distribution or signing approval is recorded. |
| Selection and conditional surfaces | **BLOCKED**. No supported third-party access established for editor selection, adornments, Object Explorer, native results tabs or live connection context. If a pane becomes supportable, offer clearly labeled paste, explicit file and target selection, and in-pane actions. Never infer automatic selection from paste or reuse host credentials. |

### Observed inventory, separate from host qualification

These are read-only observations of the existing workstation through WSL2.
No disposable snapshot was identified. No host package target framework was selected.

| Surface | Observation |
| --- | --- |
| Windows | Professional client, 26H2, build 26300.10251, 64-bit. Clean image and lifecycle eligibility **NOT_RUN**. Check the [supported OS and runtime matrix](https://learn.microsoft.com/en-us/ssms/system-requirements) on the proposed VM. |
| SSMS | Installer channel `SSMS.22.SSMS.Release`, display version 22.13.0, installation and executable product version `22.13.12503.80`, PE x86-64. Executable SHA-256 `96587546588c90cf6e682e2a48c79cb8ffc0e32484004452a007ae81b2eed04d`. |
| Windows tools | Visual Studio Community 18.12.2 (18.12.12430.321), MSBuild x64 18.12.3.55912. Installer selections include VSSDK 18.12.12405.243, managed desktop and .NET Framework 4.8 SDK. Windows SDK headers 10.0.26100.0. These selections confer no SSMS API support. |
| Runtime | Windows .NET Framework Release 534296 meets the [4.8.1 minimum](https://learn.microsoft.com/en-us/dotnet/framework/install/how-to-determine-which-versions-are-installed). SSMS 22 requires 4.8 to run. Windows x64 .NET SDK directories include 10.0.405 and 11.0.101. Portable Core builds are recorded separately. |

## Recheck on an authorized disposable Windows image

1. Record the clean snapshot identifier and date. Check OS servicing and the exact build against the linked documents. Run the following read-only inventory with PowerShell without profiles. Record only version, channel, architecture and file hash.

```powershell
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' |
    Format-List EditionID, DisplayVersion, CurrentBuild, UBR, InstallationType
[Environment]::Is64BitOperatingSystem
(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full').Release
Get-ChildItem "$env:ProgramData\Microsoft\VisualStudio\Packages\_Instances\*\state.json" |
    ForEach-Object {
        $instance = Get-Content -Raw -LiteralPath $_.FullName | ConvertFrom-Json
        $instance | Format-List channelId, installationVersion
        $instance.catalogInfo.productDisplayVersion
        $instance.product.chip
        $instance.selectedPackages | Where-Object { $_.id -match 'VSSDK|4\.8\.SDK|Windows11SDK' } |
            Format-List id, version
        if ($instance.product.id -eq 'Microsoft.VisualStudio.Product.Ssms') {
            $exe = Join-Path $instance.installationPath 'Common7\IDE\Ssms.exe'
            (Get-Item -LiteralPath $exe).VersionInfo.ProductVersion
            (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
        }
    }
```

2. **Stop before installing an extension.** Confirm the test environment is disposable and installation there is approved. Vendor support is no longer a gate. If docking fails on the qualified build, return the host choice to product per PRD p. 4. A companion app would require a separate scope decision.
3. After that approval, capture a standard-user baseline and perform the disconnected checks below. Upgrade, rollback, unload and editor impact remain **NOT_RUN**. Keep the lab free of saved connections and restored query windows.

## F01.2–F01.5 smoke test (NOT_RUN)

Use an authorized disposable Windows profile. Preserve an ordinary SSMS installation as the control. Leave the query editor disconnected.

1. Install the approved test package through the verified route. Open and dock the pane.
2. In a disconnected editor, enter three synthetic statements and select the second one.

```sql
SELECT 1 AS FirstValue;
SELECT 2 AS SelectedValue;
SELECT 3 AS LastValue;
```

3. Invoke the command and confirm the pane receives only the selected text. If using paste, record the fallback and leave automatic selection unverified.
4. Record connection state before and after each action. Confirm no connection is opened and no query executes. Cancel a simulated local operation and verify the editor stays usable.
5. Connect the pane to the packaged worker from F03.2, following [what the host must do](worker-protocol.md#what-the-host-must-do). Confirm that it connects, that a cancel is answered within 250 ms, and that a worker with another protocol version shows a readable error. Confirm that no `dotnet-diagnostic` pipe exists for the worker and that it exits when SSMS closes or crashes.
6. Close and reopen the pane, restart SSMS, then remove the package. Confirm normal startup and no remaining command.
7. Record versions, test date, exact reproduction, result, sanitized diagnostics, reviewer and unresolved items. Never mark the host qualified based on a mocked adapter.
