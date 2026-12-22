"""Check an SSMS extension package before anyone installs it. Reads files only.

Usage: py -3 check_vsix.py <file.vsix> [--project <folder>]
Prints each problem and exits 1 if there is one.
"""
import argparse
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from urllib.parse import unquote

NS = {"v": "http://schemas.microsoft.com/developer/vsx-schema/2011"}
# SSMS loads its own copies of these. A second copy can break SSMS or another extension.
HOST_LIBRARIES = re.compile(
    r"^(Microsoft\.(Internal\.)?VisualStudio\.|Microsoft\.SqlServer\.|Microsoft\.Data\.SqlClient|"
    r"System\.Data\.SqlClient|Newtonsoft\.Json|EnvDTE|"
    r"(SqlWorkbench|SQLEditors|SqlPackageBase|ConnectionDlg|ObjectExplorer|SqlMgmt)\b)", re.I)
CODE_BASE = re.compile(r'"CodeBase"\s*=\s*"\$PackageFolder\$[\\/]+([^"]+)"', re.I)
USER_PATH = re.compile(rb"[A-Z]:[\\/]+Users[\\/]+[^\\/\x00\"<>|]+", re.I)
SOURCES = {".cs", ".csproj", ".vsct", ".vsixmanifest", ".xaml", ".resx"}


def bounded(version_range):
    """True if the range has an upper limit, such as [22.13,22.14). A single version means only that version."""
    version = r"\s*\d[\d.]*\s*"
    return bool(re.fullmatch(rf"{version}|\[{version}\]|[\[(]({version}|\s*),{version}[\])]", (version_range or "").strip()))


def entry(name):
    """The name as a file system shows it. A package stores a space as %20, and a manifest can use backslashes."""
    return unquote(name or "").replace("\\", "/")


def text(content):
    return content.decode("utf-16" if content[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace")


def check(vsix, project=None):
    problems = []
    if not vsix.is_file():
        return [f"There is no package at {vsix}. Check that Microsoft.VsSDK.targets is imported after Sdk.targets."]
    if project:
        newer = [p.name for p in project.rglob("*") if p.suffix.lower() in SOURCES
                 and not {"bin", "obj"} & set(p.relative_to(project).parts)
                 and p.stat().st_mtime > vsix.stat().st_mtime]
        if newer:
            problems.append(f"The package is older than {', '.join(sorted(newer))}. Build again.")
    try:
        with zipfile.ZipFile(vsix) as package:
            files = {entry(name): package.read(name) for name in package.namelist() if not name.endswith("/")}
        manifest = ET.fromstring(files["extension.vsixmanifest"])
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as error:
        return problems + [f"The package or its manifest cannot be read ({type(error).__name__})."]

    identity = manifest.find("v:Metadata/v:Identity", NS)
    if identity is None:
        problems.append("The manifest has no Identity.")
    else:
        print(f"{identity.get('Id')} {identity.get('Version')}")

    installation = manifest.find("v:Installation", NS)
    if installation is not None and installation.get("AllUsers", "").strip().lower() in ("true", "1"):
        problems.append("AllUsers is on. The extension would reach every profile, including the everyday one.")
    targets = manifest.findall("v:Installation/v:InstallationTarget", NS)
    if not targets:
        problems.append("The manifest has no installation target.")
    for target in targets:
        name, versions = target.get("Id"), target.get("Version")
        print(f"target {name} {versions}")
        if name != "Microsoft.VisualStudio.Ssms":
            problems.append(f"Target {name} is not SSMS.")
        if not bounded(versions):
            problems.append(f"Version range {versions} has no upper limit. Cover only tested SSMS builds.")
        if target.findtext("v:ProductArchitecture", "", NS).strip() not in ("amd64", "arm64"):
            problems.append("An installation target has no valid ProductArchitecture.")

    needed = [p.get("Id") for p in manifest.findall("v:Prerequisites/v:Prerequisite", NS)]
    if "Microsoft.VisualStudio.Component.CoreEditor" not in needed:
        problems.append("The CoreEditor prerequisite is missing.")

    packages = [entry(a.get("Path")) for a in manifest.findall("v:Assets/v:Asset", NS)
                if a.get("Type") == "Microsoft.VisualStudio.VsPackage"]
    if not packages:
        problems.append("No VsPackage asset is listed, so SSMS would not load the extension.")
    for path in packages:
        if path not in files:
            problems.append(f"The manifest lists {path}, which is not in the package.")
        elif path.lower().endswith(".pkgdef"):
            for library in CODE_BASE.findall(text(files[path])):
                if (Path(path).parent / entry(library)).as_posix() not in files:
                    problems.append(f"{path} loads {library}, which is not in the package.")

    for name, content in sorted(files.items()):
        print(f"{len(content):>10} {name}")
        if " " in name:
            problems.append(f"File name contains a space: {name}")
        # The worker is a separate program and may ship its own libraries, in a folder named worker.
        if not name.lower().startswith("worker/") and HOST_LIBRARIES.match(Path(name).name) \
                and name.lower().endswith(".dll"):
            problems.append(f"Do not ship a library that SSMS provides outside the worker folder: {name}")
        if USER_PATH.search(content) or USER_PATH.search(content.replace(b"\x00", b"")):
            problems.append(f"{name} contains the path of a user folder.")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("vsix", type=Path)
    parser.add_argument("--project", type=Path, help="project folder, to detect a package older than its source")
    args = parser.parse_args()
    if args.project and not args.project.is_dir():
        parser.error(f"{args.project} is not a folder")
    problems = check(args.vsix, args.project)
    for problem in problems:
        print(f"PROBLEM {problem}", file=sys.stderr)
    if not problems:
        print("Package check passed. It has not been tested in SSMS.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
