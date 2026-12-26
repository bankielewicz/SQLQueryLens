"""Build, run the Core and worker tests, and check the branch coverage of every project in src.

Run from anywhere: py -3 tools/check_coverage.py [--output <folder for the report>]
Needs `dotnet tool restore` once. Exits 1 if the build or a test fails, or if a project is below the floor.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

FLOOR = 90  # Percent of branches, for each project in src. Only the project owner lowers it.
TEST_PROJECT = "tests/QueryAnalyzer.Core.Tests"
# By default the coverage tool leaves out code with some attributes, such as ExcludeFromCodeCoverage, and code in folders with some
# names, such as ExternalApis. It does not say so, which would exempt code from the floor without anyone deciding it.
SETTINGS = """<Configuration><CodeCoverage>
<Attributes mergeDefaults="False"><Exclude /></Attributes>
<Sources mergeDefaults="False"><Exclude /></Sources>
</CodeCoverage></Configuration>"""


class Failed(Exception):
    """The coverage could not be measured. The message says why."""


def projects_in(root, folder):
    source = root / folder
    # Any depth and any language, so that a project cannot be missed. Build output is not source.
    return sorted(path for path in source.rglob("*.*proj") if not {"bin", "obj"} & set(path.relative_to(source).parts))


def ask(root, project, name, run):
    """The value of a project property. A project can change its assembly name and its output folder."""
    answer = run(["dotnet", "msbuild", str(project), "-nologo", "-p:Configuration=Release", f"-getProperty:{name}"],
                 cwd=root, capture_output=True, encoding="utf-8")
    value = answer.stdout.strip()
    if answer.returncode or not value:
        raise Failed(f"MSBuild did not give the {name} of {project}.")
    return value


def read(report):
    """Lines of each project: {project: [(file, line, hits, covered branches, all branches)]}."""
    projects = {}
    for package in ET.parse(report).getroot().iter("package"):
        lines = projects.setdefault(package.get("name"), [])
        for code in package.iter("class"):
            # The class list adds up its methods. Keep classes apart, because a lambda has its own class for the same line.
            for line in code.findall("lines/line"):
                covered = total = 0
                if (line.get("branch") or "").lower() == "true":
                    match = re.search(r"\((\d+)/(\d+)\)", line.get("condition-coverage") or "")
                    covered, total = map(int, match.groups()) if match else (0, 0)
                    if not 0 < total >= covered:
                        raise ValueError("A branch line has no usable counts.")
                file = code.get("filename", "").replace("\\", "/")
                lines.append((file, int(line.get("number")), int(line.get("hits")), covered, total))
    return projects


def check(names, report):
    try:
        projects = read(report)
    except (OSError, ET.ParseError, TypeError, ValueError) as error:
        return [f"The coverage report cannot be read ({type(error).__name__})."]
    problems = []
    for name in names:
        lines = projects.get(name)
        # The tool leaves out what it could not measure, so silence is not a pass.
        if not lines:
            problems.append(f"{name} is not in the report, so its coverage is unknown.")
            continue
        if not any(hits for _, _, hits, _, _ in lines):
            problems.append(f"{name} never ran during the tests.")
            continue
        covered, total = (sum(line[i] for line in lines) for i in (3, 4))
        print(f"{name}: {covered} of {total} branches" + (f", {100 * covered / total:.2f}%" if total else ""))
        if 100 * covered < FLOOR * total:
            missed = sorted({(file.rsplit(f"/{name}/", 1)[-1], number) for file, number, _, ran, every in lines if ran < every})
            gaps = ", ".join(f"{file}:{number}" for file, number in missed)
            problems.append(f"{name} covers {covered} of {total} branches. The floor is {FLOOR}%. Not fully covered: {gaps}")
    # One project can have no branches. If none has any, the report lost them.
    if not problems and not any(line[4] for name in names for line in projects[name]):
        problems.append("The report has no branch data, so the floor cannot be checked.")
    return problems


def measure(root, report, run):
    """Build, run the tests and write the report. Returns the assembly name of each project in src."""
    # Only one test program runs, so any other project would look tested without ever running.
    others = [str(path.relative_to(root)) for path in projects_in(root, "tests") if path.parent != root / TEST_PROJECT]
    if others:
        raise Failed(f"These projects in tests are not run: {', '.join(others)}")
    # A build that skips unchanged code does not repeat its warnings, so compile everything again.
    if run(["dotnet", "build", TEST_PROJECT, "-c", "Release", "-warnaserror", "--no-incremental", "--nologo"], cwd=root).returncode:
        raise Failed("The build failed.")
    names = [ask(root, project, "AssemblyName", run) for project in projects_in(root, "src")]
    if not names:
        raise Failed("No projects were found in src.")
    # They would write the same file, so one would hide the other. Windows ignores case in file names.
    if len({name.lower() for name in names}) < len(names):
        raise Failed(f"Two projects in src have the same assembly name: {', '.join(names)}")
    tests = root / ask(root, TEST_PROJECT, "TargetPath", run)
    if not tests.is_file():
        raise Failed(f"The TargetPath of {TEST_PROJECT} does not exist: {tests}")
    # A program that outlives the tests still holds its files. They stay in the temporary folder then, and the result counts.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        # The tool changes the files that it measures, so give it a copy.
        copy = Path(folder).resolve() / "tests"
        shutil.copytree(tests.parent, copy)
        # The tool ignores a settings file that does not exist, so write it here instead of trusting a path.
        settings = copy.with_name("settings.xml")
        settings.write_text(SETTINGS, encoding="utf-8")
        # The worker runs with .NET diagnostics off, which also blocks the usual way to measure. Naming the files works.
        files = [part for name in names for part in ("--include-files", str(copy / f"{name}.dll"))]
        code = run(["dotnet", "tool", "run", "dotnet-coverage", "collect", "--nologo", "--settings", str(settings),
                    "--output-format", "cobertura", "--output", str(report), *files, "dotnet", str(copy / tests.name)], cwd=root).returncode
    if code:
        raise Failed(f"The tests failed, or the coverage tool did (exit code {code}).")
    return names


def main(args=None, root=Path(__file__).resolve().parent.parent, run=subprocess.run):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, help="folder that keeps coverage.xml")
    output = parser.parse_args(args).output
    with tempfile.TemporaryDirectory() as folder:
        output = (output or Path(folder)).resolve()
        output.mkdir(parents=True, exist_ok=True)
        report = output / "coverage.xml"
        report.unlink(missing_ok=True)
        try:
            problems = check(measure(root, report, run), report)
        except Failed as failure:
            problems = [str(failure)]
    sys.stdout.flush()
    for problem in problems:
        print(f"FAIL {problem}", file=sys.stderr)
    if not problems:
        print(f"Coverage check passed. The floor is {FLOOR}% of branches in each project.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
