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
TEST_OUTPUT = f"{TEST_PROJECT}/bin/Release/net10.0"


def shipped(root):
    source = root / "src"
    # Any depth and any language, so that a project cannot be missed. Build output is not source.
    return sorted(path.stem for path in source.rglob("*.*proj") if not {"bin", "obj"} & set(path.relative_to(source).parts))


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


def check(root, report):
    names = shipped(root)
    if not names:
        return [f"No projects were found in {root / 'src'}."]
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
    return problems


def measure(root, report, run):
    if run(["dotnet", "build", TEST_PROJECT, "-c", "Release", "-warnaserror", "--nologo"], cwd=root).returncode:
        return ["The build failed."]
    with tempfile.TemporaryDirectory() as folder:
        # The tool changes the files that it measures, so give it a copy.
        copy = Path(folder).resolve() / "tests"
        shutil.copytree(root / TEST_OUTPUT, copy)
        # The worker runs with .NET diagnostics off, which also blocks the usual way to measure. Naming the files works.
        files = [part for name in shipped(root) for part in ("--include-files", str(copy / f"{name}.dll"))]
        code = run(["dotnet", "tool", "run", "dotnet-coverage", "collect", "--nologo", "--output-format", "cobertura",
                    "--output", str(report), *files, "dotnet", str(copy / "QueryAnalyzer.Core.Tests.dll")], cwd=root).returncode
    return [f"The tests failed, or the coverage tool did (exit code {code})."] if code else []


def main(args=None, root=Path(__file__).resolve().parent.parent, run=subprocess.run):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, help="folder that keeps coverage.xml")
    output = parser.parse_args(args).output
    with tempfile.TemporaryDirectory() as folder:
        output = (output or Path(folder)).resolve()
        output.mkdir(parents=True, exist_ok=True)
        report = output / "coverage.xml"
        report.unlink(missing_ok=True)
        problems = measure(root, report, run) or check(root, report)
    sys.stdout.flush()
    for problem in problems:
        print(f"FAIL {problem}", file=sys.stderr)
    if not problems:
        print(f"Coverage check passed. The floor is {FLOOR}% of branches in each project.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
