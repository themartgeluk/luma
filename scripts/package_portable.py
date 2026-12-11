#!/usr/bin/env python3
"""Build a self-contained, per-platform LUMA portable distribution."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from luma import __version__  # noqa: E402

RUNTIME_FILES = (
    "luma_runtime.c", "luma_runtime.h", "luma_vm.c", "luma_vm.h",
    "luma_stdlib.c", "luma_stdlib.h",
)
DOC_FILES = (
    "installation.md", "windows.md", "macos.md", "linux.md",
    "updating.md", "uninstalling.md", "troubleshooting.md",
    "supported-platforms.md", "distribution-architecture.md",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_managed(source: Path, target: Path, recovery: Path, entries: list[dict]) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    recovery.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    shutil.copy2(source, recovery)
    entries.append({
        "path": target.relative_to(target.parents[len(target.parts) - len(target.parts)]).as_posix()
        if False else target.as_posix(),
        "sha256": sha256(target),
        "recovery": recovery.as_posix(),
    })


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(ROOT / "dist" / "portable"))
    parser.add_argument("--vsix", default=None, help="optional VS Code extension VSIX to bundle")
    args = parser.parse_args()
    output = Path(args.output_dir).resolve()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    work = Path(tempfile.mkdtemp(prefix="luma-pyinstaller-"))
    try:
        entry = ROOT / "scripts" / "luma_entry.py"
        command = [
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
            "--onedir", "--console", "--name", "luma",
            "--distpath", str(output), "--workpath", str(work / "work"),
            "--specpath", str(work), "--paths", str(ROOT / "src"),
            "--collect-submodules", "luma", str(entry),
        ]
        subprocess.run(command, cwd=ROOT, check=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    package = output / "luma"
    executable = package / ("luma.exe" if os.name == "nt" else "luma")
    if not executable.is_file():
        raise SystemExit(f"PyInstaller did not produce the expected executable: {executable}")

    share = package / "share" / "luma"
    recovery = share / "recovery"
    runtime_target = share / "native" / "runtime"
    docs_target = share / "docs"
    extension_target = share / "vscode-extension"
    runtime_target.mkdir(parents=True, exist_ok=True)
    docs_target.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []

    for name in RUNTIME_FILES:
        source = ROOT / "native" / "runtime" / name
        target = runtime_target / name
        backup = recovery / "native" / "runtime" / name
        shutil.copy2(source, target)
        shutil.copy2(source, backup)
        entries.append({
            "path": target.relative_to(package).as_posix(),
            "sha256": sha256(target),
            "recovery": backup.relative_to(package).as_posix(),
        })

    for name in DOC_FILES:
        source = ROOT / "docs" / "install" / name
        target = docs_target / name
        backup = recovery / "docs" / name
        shutil.copy2(source, target)
        shutil.copy2(source, backup)
        entries.append({
            "path": target.relative_to(package).as_posix(),
            "sha256": sha256(target),
            "recovery": backup.relative_to(package).as_posix(),
        })

    vscode = ROOT / "editors" / "vscode"
    shutil.copytree(vscode, extension_target, dirs_exist_ok=True)
    if args.vsix:
        vsix = Path(args.vsix).resolve()
        if not vsix.is_file() or vsix.suffix.lower() != ".vsix":
            raise SystemExit("The optional VS Code extension must be an existing .vsix file.")
        target = share / "vscode" / vsix.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(vsix, target)
        backup = recovery / "vscode" / vsix.name
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(vsix, backup)
        entries.append({
            "path": target.relative_to(package).as_posix(),
            "sha256": sha256(target),
            "recovery": backup.relative_to(package).as_posix(),
        })

    install_scripts = ROOT / "packaging" / ("windows" if os.name == "nt" else "unix")
    for name in ("install.ps1", "uninstall.ps1") if os.name == "nt" else ("install.sh", "uninstall.sh"):
        shutil.copy2(install_scripts / name, package / name)

    metadata = {
        "schema": 1,
        "product": "LUMA",
        "version": __version__,
        "platform": platform.system().lower(),
        "architecture": platform.machine().lower(),
        "build_commit": os.environ.get("GITHUB_SHA", "local"),
        "files": entries,
    }
    (package / "luma-install.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (package / "INSTALL.txt").write_text(
        "LUMA portable distribution\n\n"
        "Run install.ps1 on Windows or ./install.sh on macOS/Linux.\n"
        "The installer uses a per-user location by default and does not require administrator rights.\n"
        "See share/luma/docs for platform-specific installation, update and removal guidance.\n",
        encoding="utf-8",
    )
    subprocess.run([str(executable), "version"], cwd=package, check=True)
    subprocess.run([str(executable), "setup", "--check"], cwd=package, check=True)
    print(f"Portable LUMA distribution prepared: {package}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
