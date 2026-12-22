# SSMS Project Workflow · Codex CLI 1.0.0 package

This is the local marketplace distribution of SSMS Project Workflow 1.0.0, for developing the SSMS Query Analyzer. It adds six skills to Codex. It does not install an SSMS extension or require SQL Server credentials.

## Windows PowerShell

1. Use the same Windows account and shell environment in which you run Codex. If you normally run Codex inside WSL, install in that environment instead.
2. Run `codex plugin --help` and `codex plugin list --json`. If the plugin is already installed and enabled, skip the local installation. If the plugin command or its add subcommand is missing, update Codex CLI using your original install method.
3. Extract this entire ZIP to a permanent folder. If you have already extracted it, use that folder in place of $dest and skip Expand-Archive. Example for your Downloads folder

```powershell
$dest = Join-Path $HOME "CodexMarketplaces\SSMS-1.0.0"
Expand-Archive -LiteralPath "$HOME\Downloads\SSMS-Codex-CLI-1.0.0.zip" -DestinationPath $dest
Test-Path (Join-Path $dest ".agents\plugins\marketplace.json")
codex plugin marketplace add "$dest"
codex plugin add "ssms-project-workflow@ssms-local"
codex plugin list --marketplace ssms-local --json
```

The Test-Path result should be True. If it is False, locate the extracted directory containing INSTALL.md and .agents, then use that as the marketplace root. Keep that folder in place. Version 1.0.0 is a local snapshot. Changes to the private account plugin are not automatically copied into it.

## Linux, macOS or WSL

Extract all files including dot directories. In the extracted directory containing INSTALL.md, run these commands after checking for an existing enabled installation.

```sh
codex plugin marketplace add "$PWD"
codex plugin add "ssms-project-workflow@ssms-local"
codex plugin list --marketplace ssms-local --json
```

## Check

Verify installed and enabled are true. Start a fresh Codex session in the directory containing the project's AGENTS.md. Ask “Use SSMS Project Workflow to plan F01.1. Show evidence needed for Windows and do not edit files.” Check for a host feasibility plan with an explicit testing boundary. The plugin includes a planning snapshot. Implementation requires the project checkout.

## Remove the local installation

```powershell
codex plugin remove "ssms-project-workflow@ssms-local"
codex plugin marketplace remove ssms-local
```

This removes the local plugin and unregisters its local marketplace. It does not delete the private account plugin.
