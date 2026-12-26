"""Tests for check_coverage.py. Run from the project root: py -3 -m unittest discover -s tools"""
import contextlib
import io
import os
import shutil
import subprocess
import tempfile
import unittest
import unittest.mock
import xml.etree.ElementTree as ET
from pathlib import Path

import check_coverage

ROOT = Path(__file__).resolve().parent.parent


def line(number, hits=1, branches=None):
    if branches is None:
        return f'<line number="{number}" hits="{hits}" branch="False" />'
    covered, total = branches
    return (f'<line number="{number}" hits="{hits}" branch="True" '
            f'condition-coverage="{100 * covered // total}% ({covered}/{total})" />')


def package(name, *lines, file="Code.cs"):
    # The real tool lists each line twice, once under its method and once under its class.
    body = "".join(lines)
    return (f'<package name="{name}"><classes><class name="C" filename="{file}"><methods><method name="M">'
            f'<lines>{body}</lines></method></methods><lines>{body}</lines></class></classes></package>')


class CoverageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.report = self.root / "report.xml"
        self.project("One")

    def project(self, name):
        path = self.root / "src" / name / f"{name}.csproj"
        path.parent.mkdir(parents=True)
        path.write_text("<Project />", encoding="utf-8")

    def write(self, *packages):
        self.report.write_text(f"<coverage><packages>{''.join(packages)}</packages></coverage>", encoding="utf-8")

    def problems(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return check_coverage.check([path.stem for path in check_coverage.projects_in(self.root, "src")], self.report)

    def assertProblem(self, *parts):
        found = self.problems()
        self.assertEqual(1, len(found), found)
        for part in parts:
            self.assertIn(part, found[0])

    def test_the_floor_is_90_percent(self):
        self.assertEqual(90, check_coverage.FLOOR)

    def test_the_settings_exempt_nothing(self):
        # Anything more, such as an entry below Exclude, takes code out of the floor. Only the project owner decides that.
        names = [element.tag for element in ET.fromstring(check_coverage.SETTINGS).iter()]
        self.assertEqual(["Configuration", "CodeCoverage", "Attributes", "Exclude", "Sources", "Exclude"], names)

    def test_exactly_at_the_floor_passes(self):
        self.write(package("One", line(1, branches=(9, 10))))
        self.assertEqual([], self.problems())

    def test_below_the_floor_names_the_project_and_the_gaps(self):
        self.write(package("One", line(1, branches=(6, 6)), line(27, branches=(2, 4)), file="Reader.cs"))
        self.assertProblem("One", "8 of 10", "Reader.cs:27")

    def test_just_below_the_floor_is_not_rounded_up(self):
        self.write(package("One", line(1, branches=(17999, 20000))))
        self.assertProblem("17999 of 20000")

    def test_a_good_project_does_not_hide_a_bad_one(self):
        self.project("Two")
        self.write(package("One", line(1, branches=(100, 100))), package("Two", line(1, branches=(1, 2))))
        self.assertProblem("Two", "1 of 2")

    def test_a_shipped_project_missing_from_the_report_fails(self):
        self.project("Two")
        self.write(package("One", line(1, branches=(2, 2))))
        self.assertProblem("Two", "not in the report")

    def test_a_project_that_never_ran_fails(self):
        self.write(package("One", line(1, hits=0)))
        self.assertProblem("One", "never ran")

    def test_a_project_without_branches_passes(self):
        self.project("Two")
        self.write(package("One", line(1)), package("Two", line(1, branches=(2, 2))))
        self.assertEqual([], self.problems())

    def test_a_report_without_any_branch_data_fails(self):
        self.project("Two")
        self.write(package("One", line(1)), package("Two", line(1)), package("Two.Tests", line(1, branches=(2, 2))))
        self.assertProblem("no branch data")

    def test_test_code_is_not_counted(self):
        self.write(package("One", line(1, branches=(2, 2))), package("One.Tests", line(1, branches=(0, 50))))
        self.assertEqual([], self.problems())

    def test_a_project_in_a_deeper_folder_is_not_missed(self):
        path = self.root / "src" / "Group" / "Deep" / "Deep.csproj"
        path.parent.mkdir(parents=True)
        path.write_text("<Project />", encoding="utf-8")
        self.write(package("One", line(1, branches=(2, 2))))
        self.assertProblem("Deep", "not in the report")

    def test_a_project_in_another_language_is_not_missed(self):
        (self.root / "src" / "One" / "Basic.vbproj").write_text("<Project />", encoding="utf-8")
        self.write(package("One", line(1, branches=(2, 2))))
        self.assertProblem("Basic", "not in the report")

    def test_build_output_is_not_a_project(self):
        for folder in ("bin", "obj"):
            path = self.root / "src" / "One" / folder / "Copy.csproj"
            path.parent.mkdir()
            path.write_text("<Project />", encoding="utf-8")
        self.write(package("One", line(1, branches=(2, 2))))
        self.assertEqual([], self.problems())

    def test_a_branch_line_without_usable_counts_fails(self):
        for detail in ("", 'condition-coverage="half"', 'condition-coverage="0% (0/0)"', 'condition-coverage="150% (3/2)"'):
            with self.subTest(detail):
                self.write(package("One", line(1, branches=(2, 2)), f'<line number="2" hits="1" branch="True" {detail} />'))
                self.assertProblem("cannot be read")

    def test_files_with_the_same_name_are_counted_separately(self):
        full, empty = (f'<lines>{line(5, branches=counts)}</lines>' for counts in ((2, 2), (0, 2)))
        self.write(f'<package name="One"><classes><class name="A" filename="C:\\src\\One\\A\\Reader.cs">{full}</class>'
                   f'<class name="B" filename="C:\\src\\One\\B\\Reader.cs">{empty}</class></classes></package>')
        self.assertProblem("2 of 4", " B/Reader.cs:5")

    def test_a_lambda_does_not_hide_behind_code_on_the_same_line(self):
        # The tool reports a lambda in a class of its own, with the file and line of the code around it.
        outer, inner = (f'<lines>{line(5, branches=counts)}</lines>' for counts in ((4, 4), (0, 4)))
        self.write(f'<package name="One"><classes><class name="P" filename="P.cs">{outer}</class>'
                   f'<class name="P.&lt;&gt;c" filename="P.cs">{inner}</class></classes></package>')
        self.assertProblem("4 of 8", "P.cs:5")

    def test_a_local_function_does_not_hide_behind_code_on_the_same_line(self):
        # It is a method of the same class. The class list adds the two together.
        methods = "".join(f'<method name="{name}"><lines>{line(6, branches=counts)}</lines></method>'
                          for name, counts in (("Outer", (4, 4)), ("Inner", (0, 4))))
        self.write(f'<package name="One"><classes><class name="P" filename="P.cs"><methods>{methods}</methods>'
                   f'<lines>{line(6, branches=(4, 8))}</lines></class></classes></package>')
        self.assertProblem("4 of 8", "P.cs:6")

    def test_an_unreadable_report_fails_without_a_crash(self):
        self.report.write_text("<coverage", encoding="utf-8")
        self.assertProblem("cannot be read")

    def test_a_missing_report_fails_without_a_crash(self):
        self.assertProblem("cannot be read")


class RunTests(unittest.TestCase):
    """The commands are replaced, so these need no .NET."""

    def run_main(self, exit_code, branches, build_code=0, old_report=False, assembly="One", framework="net10.0", answer=None, projects=("src/One/One.csproj",), names=None, hold=False, folder=""):
        self.commands, self.questions = [], []
        with tempfile.TemporaryDirectory() as name:
            root = Path(name, folder)
            for project in projects:
                (root / project).parent.mkdir(parents=True)
                (root / project).write_text("<Project />", encoding="utf-8")
            builds = root / check_coverage.TEST_PROJECT / "bin" / "Release"
            for folder in {"net10.0", framework}:
                (builds / folder).mkdir(parents=True)
                (builds / folder / "Tests.dll").write_text(folder, encoding="utf-8")

            good = f'<coverage><packages>{package("One", line(1, branches=(10, 10)))}</packages></coverage>'
            if old_report:
                (root / "out").mkdir()
                (root / "out" / "coverage.xml").write_text(good, encoding="utf-8")

            def fake(command, **options):
                self.commands.append(command[1])
                if command[1] == "build":
                    self.build = command
                    return subprocess.CompletedProcess(command, build_code)
                if command[1] == "msbuild":
                    self.questions.append(command)
                    name = command[-1].removeprefix("-getProperty:")
                    if answer and name in answer:
                        return subprocess.CompletedProcess(command, *answer[name])
                    own = (names or {}).get(Path(command[2]).stem, assembly)
                    value = {"AssemblyName": own, "TargetPath": builds / framework / "Tests.dll"}[name]
                    # MSBuild answers in UTF-8. Before version 3.15, Python reads that with the code page of Windows unless told otherwise.
                    return subprocess.CompletedProcess(command, 0, f"{value}\n".encode().decode(options.get("encoding") or "cp1252"))
                self.measure = command
                if hold:
                    self.held = open(command[-1], "rb")
                self.measured = [path.read_text(encoding="utf-8") for path in Path(command[-1]).parent.iterdir()]
                if old_report:
                    return subprocess.CompletedProcess(command, exit_code)
                target = Path(command[command.index("--output") + 1])
                target.write_text(f'<coverage><packages>{package(assembly, line(1, branches=branches))}</packages></coverage>',
                                  encoding="utf-8")
                return subprocess.CompletedProcess(command, exit_code)

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as errors:
                return check_coverage.main(["--output", str(root / "out")], root=root, run=fake), errors.getvalue()

    def test_passing_tests_and_enough_coverage_pass(self):
        self.assertEqual((0, ""), self.run_main(0, (10, 10)))

    def test_failing_tests_fail_even_with_full_coverage(self):
        # A crash has its own exit code. The last one is an unhandled .NET exception.
        for exit_code in (1, 3, 0xE0434352):
            with self.subTest(exit_code):
                code, errors = self.run_main(exit_code, (10, 10))
                self.assertEqual(1, code)
                self.assertIn("tests failed", errors)

    def test_low_coverage_fails_even_when_the_tests_pass(self):
        code, errors = self.run_main(0, (1, 10))
        self.assertEqual(1, code)
        self.assertIn("1 of 10", errors)

    def test_it_builds_first_so_an_old_build_cannot_pass(self):
        self.run_main(0, (10, 10))
        self.assertEqual("build", self.commands[0])
        self.assertEqual(["build", "tool"], [command for command in self.commands if command != "msbuild"])

    def test_it_measures_the_configuration_that_it_builds(self):
        # Otherwise it could measure an old build beside the new one.
        self.run_main(0, (10, 10))
        self.assertEqual("Release", self.build[self.build.index("-c") + 1])
        self.assertEqual({"-p:Configuration=Release"}, {part for command in self.questions for part in command if part.startswith("-p:")})

    def test_it_compiles_again_so_an_earlier_build_cannot_hide_a_warning(self):
        self.run_main(0, (10, 10))
        self.assertIn("-warnaserror", self.build)
        self.assertIn("--no-incremental", self.build)

    def test_a_build_for_an_earlier_framework_is_not_measured(self):
        self.assertEqual((0, ""), self.run_main(0, (10, 10), framework="net11.0"))
        self.assertEqual(["net11.0"], self.measured)
        self.assertEqual("Tests.dll", Path(self.measure[-1]).name)

    def test_a_project_with_its_own_assembly_name_is_measured(self):
        self.assertEqual((0, ""), self.run_main(0, (10, 10), assembly="Other.Name"))
        self.assertIn("Other.Name.dll", [Path(part).name for part in self.measure])

    def test_two_projects_with_one_assembly_name_fail(self):
        # Both would write the same file, so one would hide the other. Windows ignores case in file names.
        for name in ("One", "ONE"):
            with self.subTest(name):
                code, errors = self.run_main(0, (10, 10), projects=["src/One/One.csproj", "src/Two/Two.csproj"], names={"Two": name})
                self.assertEqual(1, code)
                self.assertIn("same assembly name", errors)

    def test_a_folder_name_outside_ascii_works(self):
        self.assertEqual((0, ""), self.run_main(0, (10, 10), folder="José ł"))

    def test_a_project_that_msbuild_cannot_describe_fails(self):
        for name, reply in (("AssemblyName", (1, "error MSB4019")), ("AssemblyName", (0, "\n")),
                            ("TargetPath", (0, "\n")), ("TargetPath", (0, "missing/Tests.dll\n"))):
            with self.subTest(name=name, reply=reply):
                code, errors = self.run_main(0, (10, 10), answer={name: reply})
                self.assertEqual(1, code)
                self.assertIn(name, errors)
                self.assertNotIn("tool", self.commands)

    def test_a_project_in_tests_that_is_not_run_fails(self):
        own = [f"{check_coverage.TEST_PROJECT}/Tests.csproj", "src/One/One.csproj"]
        self.assertEqual((0, ""), self.run_main(0, (10, 10), projects=own))
        for other in ("tests/Other.Tests/Other.Tests.csproj", "tests/Group/Deep/Deep.fsproj", f"{check_coverage.TEST_PROJECT}/Nested/Nested.csproj"):
            with self.subTest(other):
                code, errors = self.run_main(0, (10, 10), projects=[*own, other])
                self.assertEqual(1, code)
                self.assertIn(Path(other).name, errors)
                self.assertNotIn("Tests.csproj,", errors)

    def test_the_coverage_tool_gets_the_full_path_of_the_copy(self):
        # A temporary folder can have a second spelling, such as RUNNER~1 on a GitHub machine. A link stands in for it.
        with tempfile.TemporaryDirectory() as name:
            real, link = Path(name).resolve() / "real", Path(name).resolve() / "link"
            real.mkdir()
            if os.name == "nt":
                subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(real)], check=True, capture_output=True)
            else:
                link.symlink_to(real)
            with unittest.mock.patch.object(tempfile, "tempdir", str(link)):
                self.run_main(0, (10, 10))
        paths = [part for part in self.measure if part.endswith(".dll")]
        self.assertEqual(2, len(paths))
        self.assertEqual([], [path for path in paths if real not in Path(path).parents])

    def test_a_process_that_outlives_the_tests_does_not_hide_the_result(self):
        # Windows does not delete a file that is still in use, such as a program that a test started and did not stop.
        for exit_code, expected, message in ((0, 0, ""), (1, 1, "tests failed")):
            with self.subTest(exit_code), tempfile.TemporaryDirectory() as folder, unittest.mock.patch.object(tempfile, "tempdir", folder):
                try:
                    code, errors = self.run_main(exit_code, (10, 10), hold=True)
                finally:
                    self.held.close()
                self.assertEqual(expected, code)
                self.assertIn(message, errors)

    def test_no_shipped_projects_fails(self):
        code, errors = self.run_main(0, (10, 10), projects=["elsewhere/One.csproj"])
        self.assertEqual(1, code)
        self.assertIn("No projects", errors)

    def test_a_failed_build_stops_before_the_tests(self):
        code, errors = self.run_main(0, (10, 10), build_code=1)
        self.assertEqual(1, code)
        self.assertIn("build failed", errors)
        self.assertEqual(["build"], self.commands)

    def test_a_report_from_an_earlier_run_does_not_count(self):
        code, errors = self.run_main(0, None, old_report=True)
        self.assertEqual(1, code)
        self.assertIn("cannot be read", errors)


class RealToolTests(unittest.TestCase):
    """Builds and measures a small project. Needs .NET and the coverage tool, which ignores settings that it does not know."""

    PROJECT = '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework>{0}</PropertyGroup>{1}</Project>'
    # By default the tool leaves out code with these attributes and code in a folder with this name, and does not say so.
    HIDDEN = """using System.Diagnostics; using System.Diagnostics.CodeAnalysis;
public static class Hidden {
    [ExcludeFromCodeCoverage] public static int A(int value) => value > 0 ? value * 2 : 0;
    [DebuggerNonUserCode] public static int B(int value) => value > 0 ? value * 2 : 0;
    [DebuggerHidden] public static int C(int value) => value > 0 ? value * 2 : 0;
}"""
    FILES = {
        "src/One/One.csproj": PROJECT.format("", ""),
        "src/One/Tested.cs": "public static class Tested { public static int Twice(int value) => value > 0 ? value * 2 : 0; }",
        "src/One/Hidden.cs": HIDDEN,
        "src/One/ExternalApis/Folder.cs": "public static class Folder {\n    public static int D(int value) => value > 0 ? value * 2 : 0;\n}",
        f"{check_coverage.TEST_PROJECT}/Tests.csproj": PROJECT.format(
            "<OutputType>Exe</OutputType>", '<ItemGroup><ProjectReference Include="../../src/One/One.csproj" /></ItemGroup>'),
        f"{check_coverage.TEST_PROJECT}/Program.cs": "return Tested.Twice(1) == 2 && Tested.Twice(-1) == 0 ? 0 : 1;",
    }

    def test_an_attribute_or_a_folder_name_cannot_hide_code(self):
        log = []

        def logged(command, **options):
            done = subprocess.run(command, **{"capture_output": True, "encoding": "utf-8", "errors": "replace", **options})
            log.append(f"{done.stdout}{done.stderr}")
            return done

        # A build server can hold the folder for a while.
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
            root = Path(name)
            for file, content in self.FILES.items():
                (root / file).parent.mkdir(parents=True, exist_ok=True)
                (root / file).write_text(content, encoding="utf-8")
            # The same SDK and tool as the project itself. Only the workflow has a global.json.
            for file in (".config/dotnet-tools.json", "global.json"):
                if (ROOT / file).is_file():
                    (root / file).parent.mkdir(exist_ok=True)
                    shutil.copy(ROOT / file, root / file)
            with contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(output):
                code = check_coverage.main([], root=root, run=logged)
        self.assertIn("One covers 2 of 10 branches", output.getvalue(), "\n".join(log))
        for place in ("Hidden.cs:3", "Hidden.cs:4", "Hidden.cs:5", "ExternalApis/Folder.cs:2"):
            self.assertIn(place, output.getvalue())
        self.assertEqual(1, code)


if __name__ == "__main__":
    unittest.main()
