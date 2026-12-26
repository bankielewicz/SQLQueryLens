"""Tests for what the GitHub workflow relies on. Run from the project root: py -3 -m unittest discover -s tools"""
import contextlib
import io
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
# What GitHub runs, and how the rules for a PC write it.
CHECKS = {
    "python -m unittest discover -s tools": "py -3 -m unittest discover -s tools",
    "pwsh -NoProfile -File tools/Test-InstallScript.ps1": "pwsh -NoProfile -File tools/Test-InstallScript.ps1",
    "python tools/check_coverage.py --output artifacts/coverage": "py -3 tools/check_coverage.py",
    "python tools/check_format.py": "py -3 tools/check_format.py",
    "python tools/check_plan.py": "py -3 tools/check_plan.py",
}


class WorkflowTests(unittest.TestCase):
    """GitHub sees only the exit code of a program, so these tests run the checks as programs."""

    def test_a_failed_check_ends_with_exit_code_1(self):
        # Every command that the check starts is replaced and fails.
        for name in ("check_coverage.py", "check_format.py"):
            with self.subTest(name):
                commands = []

                def fail(command, **_):
                    commands.append(command)
                    return subprocess.CompletedProcess(command, 3, "", "")

                with (unittest.mock.patch("subprocess.run", fail), unittest.mock.patch("sys.argv", [name]),
                      contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()),
                      self.assertRaises(SystemExit) as end):
                    runpy.run_path(str(TOOLS / name), run_name="__main__")
                self.assertEqual(1, end.exception.code)
                self.assertTrue(commands, "It stopped before it checked anything.")

    def test_a_broken_backlog_ends_with_exit_code_1(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for folder in ("tools", "backlog", "docs/03-phase-1"):
                shutil.copytree(ROOT / folder, root / folder)
            card = root / "backlog/items/F03.md"
            text = card.read_text(encoding="utf-8")
            for expected, content in ((0, text), (1, text.replace("F03.4", ""))):
                with self.subTest(expected):
                    card.write_text(content, encoding="utf-8")
                    done = subprocess.run([sys.executable, str(root / "tools/check_plan.py")], capture_output=True)
                    self.assertEqual(expected, done.returncode, done.stderr)

    def test_the_install_script_test_ends_with_its_result(self):
        # Running it here would take too long and needs Windows, so only look at its last line.
        script = (TOOLS / "Test-InstallScript.ps1").read_text(encoding="utf-8")
        self.assertEqual("exit [int]($script:failed -gt 0)", script.splitlines()[-1])

    def test_the_workflow_runs_every_check(self):
        workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        # Comments and empty lines could stand between a command and another option of its step.
        workflow = re.sub(r"^ *(#.*)?\n", "", workflow, flags=re.M)
        # A new command must be added to the checks, and so to the rules. "|" is the script that selects the SDK.
        self.assertEqual(sorted([*CHECKS, "|"]), sorted(re.findall(r"^ +(?:- )?run: (.+)$", workflow, re.M)))
        # The step of a check has only a name and a command. A condition could skip it, and another option could let it fail.
        steps = re.findall(r"^      - name: .+\n        run: (.+)\n(?!        )", workflow, re.M)
        self.assertEqual(sorted(CHECKS), sorted(steps))
        # The same for the whole job. GitHub counts a skipped job as passed.
        self.assertNotRegex(workflow, r"(?m)^    (if|continue-on-error):")

    def test_the_rules_name_every_check(self):
        # A session that reads only one of the two files with rules must be able to run everything that GitHub runs.
        for name in ("AGENTS.md", "CLAUDE.md"):
            with self.subTest(name):
                # Only a line that starts with the command counts, because other sentences name some of these tools too.
                commands = re.findall(r"^(?:  - `)?((?:py -3|pwsh) .+)", (ROOT / name).read_text(encoding="utf-8"), re.M)
                self.assertEqual([], [check for check in CHECKS.values() if not any(command.startswith(check) for command in commands)])


if __name__ == "__main__":
    unittest.main()
