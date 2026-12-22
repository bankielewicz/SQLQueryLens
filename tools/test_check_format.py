"""Tests for check_format.py. Run from the project root: py -3 -m unittest discover -s tools"""
import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

import check_format


class FormatTests(unittest.TestCase):
    """The commands are replaced, so these need no .NET."""

    def check(self, *projects, fail=None):
        self.commands = []
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for project in projects:
                (root / project).parent.mkdir(parents=True, exist_ok=True)
                (root / project).write_text("<Project />", encoding="utf-8")

            def fake(command, **_):
                step = command[1]
                project = next(Path(part).relative_to(root).as_posix() for part in command if part.endswith("proj"))
                self.commands.append((step, project, command))
                return subprocess.CompletedProcess(command, 2 if (step, project) == fail else 0)

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as errors:
                return check_format.main(root=root, run=fake), errors.getvalue()

    def formatted(self):
        return [project for step, project, _ in self.commands if step == "format"]

    def test_every_project_in_src_and_tests_is_checked(self):
        projects = ["src/Group/New/New.csproj", "src/One/One.csproj", "tests/One.Tests/One.Tests.csproj"]
        self.assertEqual((0, ""), self.check(*projects, "spikes/Try/Try.csproj", "src/One/obj/Copy.csproj"))
        self.assertEqual(projects, self.formatted())

    def test_it_loads_the_project_and_changes_nothing(self):
        # A check of the bare folder does not know the project's symbols, so it skips code inside #if.
        self.check("src/One/One.csproj", "tests/T/T.csproj")
        commands = [command for step, _, command in self.commands if step == "format"]
        self.assertEqual(2, len(commands))
        for command in commands:
            self.assertIn("--verify-no-changes", command)
            self.assertNotIn("--folder", command)

    def test_a_badly_formatted_project_fails_and_the_rest_are_still_checked(self):
        code, errors = self.check("src/One/One.csproj", "src/Two/Two.csproj", "tests/T/T.csproj", fail=("format", "src/One/One.csproj"))
        self.assertEqual(1, code)
        self.assertIn("One.csproj", errors)
        self.assertNotIn("Two.csproj", errors)
        self.assertEqual(3, len(self.formatted()))

    def test_a_project_that_cannot_be_restored_fails(self):
        code, errors = self.check("src/One/One.csproj", "tests/T/T.csproj", fail=("restore", "tests/T/T.csproj"))
        self.assertEqual(1, code)
        self.assertIn("T.csproj", errors)

    def test_a_project_in_a_language_that_the_tool_skips_fails(self):
        # dotnet format reports success for F# without checking it.
        code, errors = self.check("src/One/One.fsproj", "src/Two/Two.vbproj", "tests/T/T.csproj")
        self.assertEqual(1, code)
        self.assertIn("One.fsproj", errors)
        self.assertEqual(["src/Two/Two.vbproj", "tests/T/T.csproj"], self.formatted())

    def test_a_folder_without_projects_fails(self):
        for project, missing in (("src/One/One.csproj", "tests"), ("tests/T/T.csproj", "src")):
            with self.subTest(missing):
                code, errors = self.check(project)
                self.assertEqual(1, code)
                self.assertIn(f"No projects were found in {missing}", errors)


if __name__ == "__main__":
    unittest.main()
