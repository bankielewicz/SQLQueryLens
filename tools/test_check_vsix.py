"""Tests for the extension package check. Run from the project root: py -3 -m unittest discover -s tools"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / ".claude/skills/ssms-extension/skills/develop/scripts/check_vsix.py"
sys.path.insert(0, str(TOOL.parent))
import check_vsix  # noqa: E402

MANIFEST = "extension.vsixmanifest"
TEXT = """<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata><Identity Id="Example" Version="0.1.0" Language="en-US" Publisher="Example" /></Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Ssms" Version="[22.13,22.14)">
      <ProductArchitecture>amd64</ProductArchitecture>
    </InstallationTarget>
  </Installation>
  <Prerequisites><Prerequisite Id="Microsoft.VisualStudio.Component.CoreEditor" Version="[18.0,19.0)" /></Prerequisites>
  <Assets><Asset Type="Microsoft.VisualStudio.VsPackage" Path="Example.pkgdef" /></Assets>
</PackageManifest>"""
# A real build writes this file in UTF-16.
PKGDEF = '[$RootKey$\\Packages\\{0}]\r\n"CodeBase"="$PackageFolder$\\Example.dll"\r\n'.encode("utf-16")


class PackageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.vsix = self.folder / "example.vsix"

    def problems(self, *replace, add=None, remove=(), project=None):
        text = TEXT
        for old, new in replace:
            self.assertEqual(1, text.count(old), old)
            text = text.replace(old, new)
        files = {MANIFEST: text, "Example.pkgdef": PKGDEF, "Example.dll": b"x", **(add or {})}
        with zipfile.ZipFile(self.vsix, "w") as package:
            for name, content in files.items():
                if name not in remove:
                    package.writestr(name, content)
        return self.check(project)

    def check(self, project=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return check_vsix.check(self.vsix, project)

    def assertProblem(self, part, found):
        self.assertTrue(any(part in problem for problem in found), found)

    def test_a_good_package_passes(self):
        self.assertEqual([], self.problems())

    def test_the_probe_manifest_passes(self):
        text = (ROOT / "spikes/host-probe/source.extension.vsixmanifest").read_text(encoding="utf-8")
        token = "|%CurrentProject%;PkgdefProjectOutputGroup|"
        self.assertIn(token, text)
        self.assertEqual([], self.problems(add={MANIFEST: text.replace(token, "Example.pkgdef")}))

    def test_version_ranges(self):
        for versions, bounded in (("22.13", True), ("[22.13]", True), ("(,22.14)", True), ("[22.13,)", False),
                                  ("[22.6,]", False), ("(,)", False), ("[22.13", False), ("", False)):
            with self.subTest(versions):
                found = self.problems(("[22.13,22.14)", versions))
                self.assertEqual([], found) if bounded else self.assertProblem("no upper limit", found)

    def test_only_the_test_profile(self):
        for on in ("true", "1"):
            self.assertProblem("AllUsers is on", self.problems(("<Installation>", f'<Installation AllUsers="{on}">')))
        self.assertEqual([], self.problems(("<Installation>", '<Installation AllUsers="false">')))

    def test_only_ssms(self):
        self.assertProblem("not SSMS", self.problems(("VisualStudio.Ssms", "VisualStudio.Community")))
        self.assertProblem("ProductArchitecture", self.problems((">amd64<", ">x64<")))
        self.assertEqual([], self.problems((">amd64<", ">arm64<")))
        self.assertProblem("CoreEditor", self.problems(("Component.CoreEditor", "Component.Other")))

    def test_missing_parts(self):
        self.assertProblem("No VsPackage", self.problems(("Microsoft.VisualStudio.VsPackage", "Other")))
        self.assertProblem("not in the package", self.problems(remove=["Example.pkgdef"]))
        self.assertProblem("loads Example.dll", self.problems(remove=["Example.dll"]))
        self.assertProblem("no Identity", self.problems(("<Identity ", "<Other ")))
        self.assertProblem("no installation target", self.problems(("<InstallationTarget ", "<Other "), ("</InstallationTarget>", "</Other>")))
        self.assertProblem("cannot be read", self.problems(remove=[MANIFEST]))
        self.assertProblem("cannot be read", self.problems(add={MANIFEST: "<a"}))

    def test_libraries_that_ssms_provides(self):
        for name in ("SqlWorkbench.Interfaces.dll", "SQLEditors.dll", "ConnectionDlg.dll", "Newtonsoft.Json.dll",
                     "Microsoft.VisualStudio.Shell.15.0.dll", "Microsoft.Data.SqlClient.dll", "lib/Microsoft.SqlServer.Smo.dll",
                     "Microsoft.Internal.VisualStudio.Interop.dll", "System.Data.SqlClient.dll", "EnvDTE80.dll", "SqlPackageBase.dll",
                     "ObjectExplorer.dll", "SqlMgmt.dll"):
            with self.subTest(name):
                self.assertProblem("SSMS provides", self.problems(add={name: b"x"}))
        for name in ("ObjectExplorerNotes.dll", "worker/Microsoft.Data.SqlClient.dll", "Newtonsoft.Json.txt"):
            with self.subTest(name):
                self.assertEqual([], self.problems(add={name: b"x"}))

    def test_file_names(self):
        for name in ("read me.txt", "my%20file.txt"):
            with self.subTest(name):
                self.assertProblem("contains a space", self.problems(add={name: b"x"}))
        # A manifest may use a backslash.
        moved = {"sub/Example.pkgdef": PKGDEF, "sub/Example.dll": b"x"}
        self.assertEqual([], self.problems(('Path="Example.pkgdef"', 'Path="sub\\Example.pkgdef"'), add=moved,
                                           remove=["Example.pkgdef", "Example.dll"]))

    def test_private_paths(self):
        for encoding in ("ascii", "utf-16le"):
            with self.subTest(encoding):
                content = b"zz" + "C:\\Users\\someone\\src\\a.pdb".encode(encoding)
                self.assertProblem("user folder", self.problems(add={"Example.dll": content}))

    def test_a_missing_or_damaged_package(self):
        self.assertProblem("no package", self.check())
        self.vsix.write_bytes(b"junk")
        self.assertProblem("cannot be read", self.check())

    def test_a_package_older_than_its_source(self):
        project = self.folder / "project"
        (project / "obj").mkdir(parents=True)
        (project / "obj" / "generated.cs").write_text("x", encoding="utf-8")
        self.problems()
        os.utime(self.vsix, (1, 1))
        self.assertEqual([], self.check(project))
        (project / "a.cs").write_text("x", encoding="utf-8")
        self.assertProblem("older than a.cs", self.check(project))

    def run_tool(self, *options):
        return subprocess.run([sys.executable, str(TOOL), str(self.vsix), *options], capture_output=True, text=True)

    def test_the_exit_code(self):
        self.assertEqual(1, self.run_tool().returncode)
        self.problems()
        self.assertEqual(0, self.run_tool().returncode)

    def test_the_project_option(self):
        project = self.folder / "project"
        project.mkdir()
        (project / "a.cs").write_text("x", encoding="utf-8")
        self.problems()
        os.utime(self.vsix, (1, 1))
        done = self.run_tool("--project", str(project))
        self.assertEqual(1, done.returncode)
        self.assertIn("older than a.cs", done.stderr)
        # A wrong folder has no newer files either, so it must not pass.
        self.assertEqual(2, self.run_tool("--project", str(project / "missing")).returncode)


if __name__ == "__main__":
    unittest.main()
