using System;
using System.ComponentModel.Design;
using System.Runtime.InteropServices;
using System.Threading;
using Microsoft.VisualStudio;
using Microsoft.VisualStudio.Shell;
using Microsoft.VisualStudio.Shell.Interop;
using Microsoft.VisualStudio.TextManager.Interop;
using Task = System.Threading.Tasks.Task;

namespace QueryAnalyzer.HostProbe;

// Loads only when one of its commands is used. It has no connection, query execution, file or network code.
[PackageRegistration(UseManagedResourcesOnly = true, AllowsBackgroundLoading = true)]
[Guid("2f0d5a0e-4b57-4a5e-8f0b-6a1f3a2c9b10")]
[ProvideMenuResource("Menus.ctmenu", 1)]
[ProvideToolWindow(typeof(ProbePane), Style = VsDockStyle.Tabbed, Orientation = ToolWindowOrientation.Bottom,
    Window = ToolWindowGuids.Outputwindow, Transient = true)]
public sealed class ProbePackage : AsyncPackage
{
    private static readonly Guid Commands = new("8d6e7a35-0c1f-4a53-b0d6-3a7c5b9e4f11");

    protected override async Task InitializeAsync(CancellationToken cancellationToken, IProgress<ServiceProgressData> progress)
    {
        await JoinableTaskFactory.SwitchToMainThreadAsync(cancellationToken);
        if (await GetServiceAsync(typeof(IMenuCommandService)) is not IMenuCommandService menu) return;
        menu.AddCommand(new MenuCommand((_, _) => Open(readSelection: false), new CommandID(Commands, 0x0100)));
        menu.AddCommand(new MenuCommand((_, _) => Open(readSelection: true), new CommandID(Commands, 0x0101)));
    }

    private void Open(bool readSelection) => _ = JoinableTaskFactory.RunAsync(async () =>
    {
        try
        {
            await JoinableTaskFactory.SwitchToMainThreadAsync(DisposalToken);
            // Read before the pane takes the focus away from the editor.
            string? selection = readSelection ? ReadSelection() : null;
            var pane = (ProbePane)await ShowToolWindowAsync(typeof(ProbePane), 0, create: true, DisposalToken);
            if (readSelection) pane.View.Show(selection);
        }
        catch (Exception ex) when (!ErrorHandler.IsCriticalException(ex))
        {
            // The type only, because a message could contain query text.
            ActivityLog.TryLogError("Query Analyzer Host Probe", "The pane did not open (" + ex.GetType().Name + ").");
        }
    });

    // Null when no text editor is open. Never reads more than the selected text.
    internal static string? ReadSelection()
    {
        ThreadHelper.ThrowIfNotOnUIThread();
        return Package.GetGlobalService(typeof(SVsTextManager)) is IVsTextManager manager
            && ErrorHandler.Succeeded(manager.GetActiveView(fMustHaveFocus: 0, null, out var view)) && view is not null
            && ErrorHandler.Succeeded(view.GetSelectedText(out string text)) ? text ?? "" : null;
    }
}
