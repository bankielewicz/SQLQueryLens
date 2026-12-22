# SSMS Project Workflow 1.0.0 installation

| Field | Record |
| --- | --- |
| Time and role | 2026-12-12 02:28 UTC · Codex CLI setup and self-review |
| Scope | User-requested local plugin installation in the active WSL2 profile. No backlog item or PRD status changed. |
| Environment | Linux x86_64 WSL2, Codex CLI 0.177.3, Python 3.14.4, .NET SDK 10.0.404 |
| Baseline | Git metadata unavailable. All 19 extracted files matched the adjacent CLI ZIP, SHA-256 `4e04f2d99e5092343e1acb20ababcb4b3dc488b6747f46bd74abc74f844803ac`. |
| Changes | Added the `ssms-local` marketplace and enabled `ssms-project-workflow@ssms-local` in the WSL user configuration. Codex populated its local cache. This record is the only project source or documentation change. |

## Installation and checks

Run from the project root. Keep the [marketplace folder](../05-plugin/SSMS-Codex-CLI-1.0.0/INSTALL.md) in place.

```sh
bundle="$PWD/docs/05-plugin/SSMS-Codex-CLI-1.0.0"
plugin="$HOME/.codex/plugins/cache/ssms-local/ssms-project-workflow/1.0.0"
codex plugin marketplace add "$bundle" --json
codex plugin add ssms-project-workflow@ssms-local --json
```

| Check | Evidence | Result |
| --- | --- | --- |
| Registration and install | Both commands exited 0. `codex plugin list --marketplace ssms-local --available --json` showed installed and enabled both false before installation. `codex plugin list --marketplace ssms-local --json` then showed both true for 1.0.0 from the requested folder. | PASS |
| Installed files | `diff -qr "$bundle/plugins/ssms-project-workflow" "$plugin"` exited 0 across 17 files. | PASS |
| Discovery | A fresh `codex app-server --stdio` process with normal profile access returned all six local skills enabled via `skills/list` with a forced reload. | PASS |
| Planner | `python3 -B "$plugin/skills/plan-task/scripts/plan.py" --root "$PWD" F01.1` read the checkout and identified the disposable Windows image requirement. | PASS |
| Portable build | `dotnet build tests/QueryAnalyzer.Core.Tests -c Release -warnaserror` built net10.0 with zero warnings and errors. | PASS |
| Contracts | `dotnet run --project tests/QueryAnalyzer.Core.Tests -c Release --no-build` reported 47 passed and 0 failed. | PASS |
| Backlog consistency | `python3 tools/check_plan.py` verified 35 P1 requirements, 48 cards and 238 tasks. | PASS |
| All marketplaces | `codex plugin list --json` failed before and after installation because the separate `alphatrace-ai` root lacked a supported manifest. That entry was left intact. | FAIL |
| Archived inputs | `(cd docs && sha256sum -c SHA256SUMS.txt)` found 13 matches and one pre-existing missing file, `03-phase-1/SSMS-P1-Backlog-CSVs.zip`. No archive was changed. | FAIL |
| Windows and SQL | Native Windows Codex, SSMS host validation and SQL execution were outside the requested WSL setup. | NOT_RUN |

Start a fresh WSL Codex session to use the local skills. The planner check established skill functionality only. F01.1 still requires separate host evidence.
