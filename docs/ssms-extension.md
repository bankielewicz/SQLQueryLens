# Building the SSMS extension

How to build, install and test the Query Analyzer extension for SSMS 22, with sources. It supports [F01](../backlog/items/F01.md) and was researched on 22 December 2026. The research read web pages and public code. Only the items marked **Tested here** were run on our side, and none of it has run inside SSMS yet.

| Label | Meaning |
| --- | --- |
| **Microsoft** | Stated in Microsoft documentation. Most of it is written for Visual Studio, which SSMS 22 is built on, and not for SSMS. |
| **In use** | Seen in the code of published SSMS 22 extensions. |
| **Reported** | Stated by one author or user. Not confirmed. |
| **Tested here** | Run on this project's workstation. |

## Recommended design

1. An in-process Visual Studio package for .NET Framework 4.8, installed from a VSIX file.
2. A thin extension: commands, one dockable pane, reading the selection, and starting the worker. No analysis and no SQL connection.
3. Only public Visual Studio interfaces. No references to SSMS's own libraries.
4. The existing .NET 10 worker as a separate program inside the VSIX, over standard input and output.
5. A version range that covers only tested SSMS builds, retested for every SSMS update.

This matches the plan. The research found no reason to change it.

## What Microsoft supports

- **Microsoft:** ["Third-party extensions are not supported. SSMS does not actively block them from loading"](https://learn.microsoft.com/en-us/ssms/faq). Feedback about them is closed without investigation. This project therefore owns all support.
- **Microsoft:** the [SSMS 22 license](https://learn.microsoft.com/en-us/legal/sql/ssms/sql-server-management-studio-22-license-terms), section 6, covers extensions. [Host evidence](host-evidence.md) records what it asks for.
- No Microsoft tutorial for SSMS 21 or 22 extensions was found.
- **Reported:** Microsoft's newer extension type, which runs in a separate process, [cannot be installed in SSMS 22](https://github.com/mnigliazzo/sqlfluff-extension-ssms/pull/82). One developer reached this by examining the installer. That leaves the in-process package.

## The package

| Topic | Use | Basis |
| --- | --- | --- |
| Project | SDK-style, `net48`, `Microsoft.VisualStudio.SDK` and `Microsoft.VSSDK.BuildTools` | In use, for example [SSMS Helper](https://github.com/emretor/ssms-helper). Tested here: builds |
| Packaging step | Import `Microsoft.VsSDK.targets` after `Sdk.targets`. Without it the project compiles but creates no VSIX, and gives no error. With it, both `dotnet build` and Visual Studio's MSBuild create the package | Tested here. One project reports that `dotnet build` cannot, but it uses the older project style |
| Target | `Microsoft.VisualStudio.Ssms`, `amd64`, with a bounded range such as `[22.13,22.14)` | In use. The [schema](https://learn.microsoft.com/en-us/visualstudio/extensibility/vsix-extension-schema-2-0-reference?view=vs-2022) explains ranges but does not list SSMS |
| Prerequisite | `Microsoft.VisualStudio.Component.CoreEditor`, `[18.0,19.0)`. The build fails without one, with error `VSSDK1311` | Tested here. SSMS 22.13 contains it as 18.13 |
| Scope | Leave `AllUsers` off, so that the package installs for one user | [Microsoft](https://learn.microsoft.com/en-us/visualstudio/extensibility/vsix-extension-schema-2-0-reference?view=vs-2022) |
| Contents | Only our own files. Leave out every Visual Studio, SSMS, SqlClient and SMO library | In use |
| File names | No spaces | [Microsoft](https://learn.microsoft.com/en-us/visualstudio/extensibility/anatomy-of-a-vsix-package) |
| Version | Raise it for every build that will be installed. The installer refuses the same version | Reported by several authors |

**Install** with the `VSIXInstaller.exe` in SSMS's own `Common7\IDE` folder. Double-clicking [can open the Visual Studio installer instead](https://www.brentozar.com/archive/2026/05/announcing-the-ssms-statisticsparser-extension/). **Remove** with `VSIXInstaller.exe /uninstall:<extension ID>`. Microsoft has no reference page for these switches that we could find.

**Signing** is optional for loading. Microsoft [recommends it](https://learn.microsoft.com/en-us/visualstudio/extensibility/signing-vsix-packages) and has replaced VSIXSignTool with the `sign` tool. Microsoft's signing service is limited to certain countries and, for individuals, to the [United States and Canada](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart). Microsoft does not say what the installer shows for an unsigned package. **Reported:** in SSMS 22 it shows ["Digital Signature: None"](https://github.com/MazeW/SqlResultToolkit#sharing-it) and still installs.

## Commands and menus

- Declare commands in a `.vsct` file. This is the documented route.
- **Tools menu:** works for several SSMS 22 extensions. Use it as the main entry point.
- **A menu of our own on the menu bar:** avoid it. SSMS 22 reportedly [moves such menus into an Extensions menu that it does not show](https://github.com/alint997/SSMSPlus).
- **Right-click in a query window:** three projects report that the standard editor menu, `IDM_VS_CTXT_CODEWIN`, [does not appear there](https://github.com/mnigliazzo/sqlfluff-extension-ssms/issues/27). Four extensions use an SSMS menu instead: group `{33F13AC3-80BB-4ECB-85BC-225435603A5E}`, ID `0x0050`. Microsoft does not document that ID. [One of them](https://github.com/honhwa/SqlAssist.Ssms22) notes that SSMS switches to the standard menu for SQL object documents and while debugging, so a complete solution needs both. The host probe uses both. See [Decisions](#decisions-needed).
- **Shortcuts:** SSMS already uses many key combinations, and authors report clashes. Authors also disagree on whether shortcuts in a `.vsct` file work. [One says](https://github.com/dislhaas/dislPoorMansTSqlFormatter-SSMS22/blob/HEAD/PoorMansTSqlFormatter.SSMS21.VSIX/FormatSqlCommand.cs) that SSMS 22 adds them only to the "Default" key scheme. Ship without a default shortcut until one is tested.

## The pane

- Use a `ToolWindowPane` registered with `ProvideToolWindow`, and open it with `ShowToolWindowAsync`. Published extensions dock panes this way, for example [QueryPoller](https://github.com/jvanlaar593/QueryPoller).
- Set `Transient = true` at first, so that SSMS does not reopen the pane, and load our code, every time it starts.
- Take colors from the [theme resources](https://learn.microsoft.com/en-us/visualstudio/extensibility/ux-guidelines/colors-and-styling-for-visual-studio) and never hardcode them. Users can customize themes, so test more than light, dark and high contrast.
- **Old color names:** Microsoft warns that they [can leave the theming incomplete](https://learn.microsoft.com/en-us/visualstudio/extensibility/migration/modernize-theme-colors) in Visual Studio 2026. **Reported:** in the tinted themes of SSMS 22 they [give only neutral gray](https://github.com/honhwa/SqlAssist.Ssms22/blob/HEAD/docs/themes.md). The host probe uses the old names, so gray there is a color finding, not a docking failure.
- Keep one control for the life of the pane and change its contents. An earlier project here found that a replaced control can stay blank after closing and reopening.
- Stop running work when the pane is hidden. Closing a pane from its title bar [only hides it](https://learn.microsoft.com/en-us/archive/blogs/dr._ex/tool-window-is-closing-or-is-it-really), according to an old Microsoft post about Visual Studio.
- **Microsoft:** SSMS users should [leave the option for screens with different pixel densities off](https://learn.microsoft.com/en-us/ssms/known-issues). Test scaling with it off.
- The planned screens are the mockups for [R1](PRD.md#mvp-screens) and [R2](PRD.md#verify-screens). They show layout and wording, not SSMS behavior.

## Reading the selected SQL

Use `IVsTextManager.GetActiveView`, then `IVsTextView.GetSelectedText`. Both are public Visual Studio interfaces, and [SqlResultToolkit](https://github.com/MazeW/SqlResultToolkit) uses them in SSMS 22. Read only when the user asks, and before the pane takes the focus. Keep paste as the fallback. No public way to get the statement at the cursor was found, so that would need our own parsing.

Results, messages, plans and the current connection have no interface documented for SSMS 21 or 22. Extensions that read them use internal SSMS code, and that is what breaks in updates.

## Keep away from the connection

[AGENTS.md](../AGENTS.md) rules out using the editor's credentials and running the user's SQL by accident. Extension authors report these ways to do either one without meaning to:

| Avoid | Why |
| --- | --- |
| `UIConnectionInfo.Password` and similar fields | They hold the login's secret. Some published extensions read them |
| `SqlConnectionInfo.CreateConnectionObject()` | Opens a new connection with the editor's credentials |
| The query window's own connection | Shares the user's transaction, temporary tables and settings |
| The `Query.Execute` command | Runs the user's SQL |
| Expanding or searching Object Explorer from code | Sends queries to the server and takes the focus |

F01.3 asks for the connection state before and after use. Note it by eye from the SSMS status bar. No documented interface gives it, and the undocumented object that does also holds the password. **Reported:** the [database name it leads to](https://github.com/thomasjbarrett82/ssms-vsix-extension-skill/blob/0690d81643a693266d76d0d962b6002c8ec3728a/skills/ssms-extension/references/query-editor.md) comes from the connection, not from a later `USE`.

For plans, let the user open or paste a plan. For live evidence in R3, the user gives the worker its own connection.

## Threads and startup

- Use `AsyncPackage` with background loading and no automatic loading. The package then loads on the first use of a command. ([Microsoft](https://learn.microsoft.com/en-us/visualstudio/extensibility/how-to-use-asyncpackage-to-load-vspackages-in-the-background))
- Switch to the UI thread with `SwitchToMainThreadAsync`. Never block it with `Task.Wait()` or `Task.Result`. ([rules](https://microsoft.github.io/vs-threading/docs/threading_rules.html))
- Keep the threading analyzers on, with warnings as errors.
- Catch every exception at the edge of a command. An unhandled one can take SSMS down. Log the exception type only, because a message can contain SQL.

## Starting the worker

Released Visual Studio extensions do ship and start their own .NET program, for example [VS-MCPServer](https://github.com/CodingWithCalvin/VS-MCPServer) and [EF QueryLens](https://github.com/querylenshq/ef-querylens). No released SSMS extension that does so was found, so this is a real risk to test early.

| Topic | Do this |
| --- | --- |
| Packaging | Add the published worker to the VSIX in a folder named `worker`. The package check allows libraries such as SqlClient only there. Find it from the extension's own location, never from a fixed path |
| Runtime | Ship the worker self-contained, as planned. Most examples need .NET installed instead, which is smaller but can fail on a user's PC |
| Closing | Put the worker in a [job object](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects) that ends it when SSMS exits or crashes. Close its input first, and force it to stop only after a time limit |
| Reading | Read output and errors all the time. Otherwise [both programs can wait on each other forever](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.processstartinfo.redirectstandardoutput?view=netframework-4.8.1) |
| First bytes | See below |

**Tested here: .NET Framework can send three extra bytes first.** If the console text encoding is UTF-8, starting a process writes a marker, `EF BB BF`, to its input before any message.

| Host program | Marker sent | Worker |
| --- | --- | --- |
| No console window, like SSMS | No | Normal start |
| Console set to UTF-8 | Yes | `faulted`, exit code 2 |

A Windows PC with the system-wide UTF-8 option on was not tested. The [.NET Framework source](https://github.com/microsoft/referencesource/blob/ec9fa9ae770d522a5b5f0607898044b7478574a3/System/services/monitoring/system/diagnosticts/Process.cs) suggests that it would send the marker even without a console. The published workaround, setting `Console.InputEncoding`, throws an error in a program without a console. The worker should instead skip this marker once, before the first message. It can never be a valid message length, because it reads as more than 12 million bytes and the limit is 1 MiB. The worker does not do this yet.

## Shared libraries and SSMS updates

- SSMS updates break extensions that depend on its internals. SSMS 22.3 [broke several](https://techcommunity.microsoft.com/blog/sqlserver/announcing-database-instructions-and-a-lot-of-fixes-in-sql-server-management-stu/4494468) after SqlClient and SMO changed. In 22.6, [another failed without an error](https://github.com/BrentOzarULTD/StatisticsParserExtension/pull/6) because an internal interface changed.
- Two extensions can load different copies of the same library in one SSMS and break each other. Ship as few libraries as possible.
- For JSON in the host, use the Newtonsoft.Json that SSMS already loads and [do not ship a copy](https://devblogs.microsoft.com/visualstudio/using-newtonsoft-json-in-a-visual-studio-extension/). That advice dates from 2019 and concerns Visual Studio. Check the version in SSMS before F01.2 relies on it.

## Testing

| Level | How | Limit |
| --- | --- | --- |
| Logic | Keep it in Core and the worker, as now | No SSMS needed |
| Extension code | [Visual Studio SDK Test Framework](https://github.com/microsoft/vssdktestfx), which imitates the services outside Visual Studio | Does not prove anything about SSMS |
| Build | GitHub's [Visual Studio 2026 image](https://github.com/actions/runner-images/blob/main/images/windows/Windows2025-VS2026-Readme.md) includes the extension tools | SSMS is not on it |
| Pane in SSMS | By hand with the [host probe](../spikes/host-probe/README.md) steps | Microsoft-hosted agents [do not support visible UI tests](https://learn.microsoft.com/en-us/azure/devops/pipelines/test/ui-testing-considerations) |

**Use a separate SSMS profile.** One source says SSMS has no separate test profile, but two projects document tests that ran in one. SSMS and its installer both accept a root suffix, which keeps test extensions and settings out of the everyday profile. [Statistics Parser](https://github.com/BrentOzarULTD/StatisticsParserExtension/blob/HEAD/docs/HOWTOTEST.md) and [SQL Safety Guard](https://github.com/nagy-ag/SQL-Safety-Guard/blob/HEAD/docs/dev/ssms-testing.md) both test SSMS 22 extensions this way:

1. Install with `VSIXInstaller.exe /rootSuffix:Exp`.
2. Run `Ssms.exe /UpdateConfiguration /RootSuffix Exp` after every install or removal. Without it, SSMS can ignore the new files even though the installer reported success.
3. Start `Ssms.exe /RootSuffix Exp /log`.

This is **reported**, not documented by Microsoft for SSMS. The probe's test script checks where the package landed and what changed outside the test profile. The separate profile is still in the same Windows account, so it does not replace the disposable Windows profile or VM that [host evidence](host-evidence.md) asks for. Extensions installed for all users would probably load in both profiles. Some published cleanup scripts also run `Ssms.exe /Setup` on the everyday profile. Do not use those.

**If SSMS fails to start or misbehaves:** remove the extension with `VSIXInstaller.exe`, then run `/UpdateConfiguration`. **Reported:** SSMS 22 has [no safe mode](https://github.com/TroBeeOne/DaffyResults), so there is no other way to start without extensions. **Microsoft:** the [activity log](https://learn.microsoft.com/en-us/ssms/ssms-utility) is `%APPDATA%\Microsoft\SSMS\<profile>\ActivityLog.xml`, and `/log` must be the last switch. The installer writes `%TEMP%\dd_VSIXInstaller_*.log`, a Visual Studio convention not yet seen here with SSMS.

## Only a test in SSMS can answer

1. Does the package install without administrator rights? **Reported:** [yes for one user](https://github.com/nagy-ag/SQL-Safety-Guard/blob/HEAD/docs/user/install.md). The one script found that asks for them [installs for all users](https://github.com/erikdarlingdata/PerformanceStudio/blob/HEAD/src/PlanViewer.Ssms/install.cmd).
2. What does the installer show for an unsigned package?
3. Which right-click menu appears in which window on 22.13.0?
4. Does the pane dock, reopen and follow the theme?
5. Does selection reading work in a query window without a connection?
6. Does removal leave files behind, and does the everyday profile stay unchanged?
7. Can the worker start from the installed folder, and can the extension be updated while it runs?

The host probe covers 1 to 6. Question 7 belongs to F01.2, when the worker is added.

## Decisions needed

| Decision | Recommendation |
| --- | --- |
| May the product use SSMS's undocumented right-click menu? F01.2 says to avoid undocumented host calls | Decide after the probe. If it confirms the reports, allow this one menu ID and keep the Tools command as the documented route. If the ID ever changes, only the right-click entry disappears |
| Should the worker skip the three-byte marker? | Yes, in F01.2, with a test |
| Signing and distribution | Still open. Settle before F01.5 |

## Code licenses

Take ideas from these projects, not code, unless the license is checked first. SSMS Schema Folders is GPL-2.0 and Object Explorer Menu is GPL-3.0. Their code cannot go into a product with a different license.
