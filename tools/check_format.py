"""Check the formatting of every project in src and tests. Changes nothing.

Run from anywhere: py -3 tools/check_format.py
Exits 1 if a project needs formatting or cannot be checked.
Not checked: code inside #if for the Release configuration or for a second target framework, and files from outside src and tests.
"""
import subprocess
import sys
from pathlib import Path

from check_coverage import projects_in


def main(root=Path(__file__).resolve().parent.parent, run=subprocess.run):
    problems = []
    for folder in ("src", "tests"):
        projects = projects_in(root, folder)
        if not projects:
            problems.append(f"No projects were found in {folder}.")
        for project in projects:
            # For other languages the tool checks nothing and still reports success.
            if project.suffix not in (".csproj", ".vbproj"):
                problems.append(f"{project.relative_to(root)} cannot be checked. dotnet format supports only C# and Visual Basic.")
                continue
            # Load each project. A check of the bare folder skips code inside #if.
            # A file that calls itself generated is skipped without a word, so include those. What the build writes into obj and what
            # packages add is not ours to format. The folders are relative to cwd. If they match nothing, the tool reports success.
            steps = (["dotnet", "restore", str(project)],
                     ["dotnet", "format", "whitespace", str(project), "--verify-no-changes", "--no-restore", "--include-generated",
                      "--include", "src/", "tests/", "--exclude", "**/obj/"])
            if any(run(step, cwd=root).returncode for step in steps):
                problems.append(f"{project.relative_to(root)} needs formatting or could not be loaded. The lines above say which.")
    sys.stdout.flush()
    for problem in problems:
        print(f"FAIL {problem}", file=sys.stderr)
    if not problems:
        print("Formatting check passed.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
