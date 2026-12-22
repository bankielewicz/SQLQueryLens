using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using Microsoft.VisualStudio.PlatformUI;
using Microsoft.VisualStudio.Shell;

namespace QueryAnalyzer.HostProbe;

[Guid("b4a3c9d2-6e1f-4f7a-9c58-0e2d7b6a1c12")]
public sealed class ProbePane : ToolWindowPane
{
    internal ProbeView View { get; } = new();

    public ProbePane() : base(null)
    {
        Caption = "Query Analyzer Host Probe";
        // One control for the life of the window, because the shell does not show a replacement after reopening.
        Content = View;
    }
}

internal sealed class ProbeView : UserControl
{
    private const int MaxCharacters = 100_000;
    private readonly TextBlock status = new() { Margin = new Thickness(0, 8, 0, 4), TextWrapping = TextWrapping.Wrap };
    private readonly TextBox sql = new()
    {
        IsReadOnly = true, AcceptsReturn = true, MinHeight = 80, FontFamily = new("Consolas"),
        VerticalScrollBarVisibility = ScrollBarVisibility.Auto, HorizontalScrollBarVisibility = ScrollBarVisibility.Auto
    };

    public ProbeView()
    {
        this.SetResourceReference(BackgroundProperty, EnvironmentColors.ToolWindowBackgroundBrushKey);
        this.SetResourceReference(ForegroundProperty, EnvironmentColors.ToolWindowTextBrushKey);
        sql.SetResourceReference(BackgroundProperty, EnvironmentColors.ToolWindowBackgroundBrushKey);
        sql.SetResourceReference(ForegroundProperty, EnvironmentColors.ToolWindowTextBrushKey);
        AutomationProperties.SetName(sql, "Selected SQL");

        using var host = Process.GetCurrentProcess();
        var about = new TextBlock
        {
            TextWrapping = TextWrapping.Wrap,
            Text = $"Test version {typeof(ProbeView).Assembly.GetName().Version.ToString(3)} in {host.ProcessName} {host.MainModule.FileVersionInfo.ProductVersion}. "
                + "Shows only the SQL you select. It opens no connection and runs nothing."
        };
        var buttons = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 8, 0, 0) };
        buttons.Children.Add(Button("Show selected SQL", () =>
        {
            ThreadHelper.ThrowIfNotOnUIThread();
            Show(ProbePackage.ReadSelection());
        }));
        buttons.Children.Add(Button("Paste SQL", () => Show(Clipboard.ContainsText() ? Clipboard.GetText() : "", "pasted")));
        buttons.Children.Add(Button("Clear", Clear));

        var layout = new DockPanel { Margin = new Thickness(12) };
        foreach (UIElement top in new UIElement[] { about, buttons, status })
        {
            DockPanel.SetDock(top, Dock.Top);
            layout.Children.Add(top);
        }
        layout.Children.Add(sql);
        Content = layout;
        Clear();
    }

    public void Show(string? text, string source = "selected")
    {
        sql.Text = text is null ? "" : text.Length > MaxCharacters ? text.Substring(0, MaxCharacters) : text;
        status.Text = text switch
        {
            null => "No query editor is open.",
            "" => source == "pasted" ? "The clipboard has no text." : "No SQL is selected.",
            { Length: > MaxCharacters } => $"Showing the first {MaxCharacters:N0} of {text.Length:N0} {source} characters.",
            _ => $"{text.Length:N0} {source} characters."
        };
    }

    private void Clear()
    {
        sql.Clear();
        status.Text = "Select SQL in the editor, then choose Show selected SQL.";
    }

    private static Button Button(string text, System.Action click)
    {
        var button = new Button { Content = text, Padding = new Thickness(10, 4, 10, 4), Margin = new Thickness(0, 0, 8, 0) };
        button.Click += (_, _) => click();
        return button;
    }
}
