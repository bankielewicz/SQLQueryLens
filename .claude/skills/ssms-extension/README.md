# SSMS extension plugin

A Claude Code plugin for this repository. It guides sessions that create or change the SSMS 22 extension: what to read, how to build and check the package, how to test in a separate SSMS profile, what the silent failures mean, and how to draw the screens.

It loads by itself when Claude Code starts in the repository root and the folder is trusted. Run a skill directly with `/ssms-extension:develop` or `/ssms-extension:mockup`.

| Part | Purpose |
| --- | --- |
| [`skills/develop/SKILL.md`](skills/develop/SKILL.md) | Working order, safety limits and a symptom table |
| [`skills/mockup/SKILL.md`](skills/mockup/SKILL.md) | When and how to draw a screen in Blender, and how to check it |
| [`skills/develop/scripts/check_vsix.py`](skills/develop/scripts/check_vsix.py) | Checks a package before anyone installs it. Needs Python 3 and reads files only |

The facts and their sources are in [`docs/ssms-extension.md`](../../../docs/ssms-extension.md), and host observations are in [`docs/host-evidence.md`](../../../docs/host-evidence.md). Update those files, not the skills, when the evidence changes. The mockups come from [`mvp_mockups.py`](../../../docs/figures/source/mvp_mockups.py). The plugin does not work outside this repository.
