---
name: mockup
description: This skill should be used when the user asks to draw, change, extend or review a mockup, screen design or illustration of the Query Analyzer pane, such as "update the mockups", "design the run preview for U32", "show how the pane would look docked" or "draw it in Blender". It should also be used before building a screen or state, and when comparing the real pane with its mockup. It covers docs/figures and docs/figures/source/mvp_mockups.py. Not for charts in reports, for writing WPF code alone, or for installing and testing the extension.
---

# Draw the extension's screens

The mockups show what to build. One script draws every `mvp-*` and `r2-*` image in Blender, so these screens share the same parts, example data and themes. The real pane is WPF, and Blender creates nothing that ships in it. A mockup is a design decision, never evidence of how SSMS behaves.

## Decide whether to draw

- Draw first when a change adds a screen or state that no mockup shows, or changes the layout or meaning of an existing one.
- Do not draw for a small wording or spacing change in code. Change the code and compare it with the mockup.
- Do not use a drawing to settle docking, focus, keyboard, scaling or theme behavior. Only SSMS can. Use `/ssms-extension:develop` for that.

## Draw

1. Read the backlog card, the PRD section and the captions of nearby figures in `docs/PRD.md`. Show only what the card's release contains.
2. Edit `docs/figures/source/mvp_mockups.py`. Use `window` and `pane` for a full-width page, a `Sheet` panel for a state, and follow `narrow` for a docked pane. Reuse the example data. Add a new image to `FIGURES` as `(name, function, theme)`, with a name that starts with `mvp-` for R1 or `r2-` for R2.
3. Take every color from the theme dictionaries. A new color needs a value in all three: `LIGHT`, `DARK` and `CONTRAST`.
4. Render the changed images to a temporary folder. Create a `source` folder inside it first, because the script also saves the scene there.:

   ```powershell
   & 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --factory-startup --python-exit-code 1 --python docs\figures\source\mvp_mockups.py -- <temporary folder> r2-verify-pass
   ```

   `--python-exit-code 1` matters: without it Blender reports success even when the script fails. A misspelled image name is skipped without an error, so check that each file was written. After changing a shared part, color or example value, leave out the names to render every image. Compare the pixels with `docs/figures`, not the hashes, because some older files contain a render date.

   Use this separate process, never a Blender window the user has open, because the script changes the scenes in it.
5. Open every new image at full size. Look for text that is cut off, overlaps or is too small.
6. Show the user the images. The owner approves screens, so do not replace an image in `docs/figures` with a different design before that.
7. Render again with `docs/figures` as the folder. Name only the changed images, so that the others keep their hashes.
8. Update the caption in `docs/PRD.md` and the handoff record.

## Check each image

- It says that it is a draft with simulated data. It has no real server, database, customer or user name.
- Missing values read as not available, never as zero. Estimates are labeled. Totals, medians and percentages match the rows shown.
- Text contrast is at least 4.5:1 in each theme drawn, and symbols 3:1. Calculate it.
- No meaning depends on color alone. In high contrast, fills disappear, so shapes need an edge.
- Speed is never shown for a rewrite with wrong results.

## Keep the scene file clean

Let the script save `mvp-mockups.blend`. Blender stores the last folder it used, which reveals the Windows user name, and the script clears it. Saving from the Blender window puts it back. The file is compressed, so searching it for the name as plain text proves nothing.

## From mockup to pane

- Take the layout, wording, states and order from the mockup. Take colors from SSMS's theme, not from the hex values in the script.
- Compare the real pane with the mockup in light, dark, high contrast and a narrow width. Use made-up SQL. Record differences, and ask the owner whether the pane or the mockup should change.
- Label a capture of the real pane with its SSMS version. Never present a mockup as one.
