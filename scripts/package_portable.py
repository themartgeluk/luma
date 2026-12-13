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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(ROOT / "dist" / "portable"))
    parser.add_argument("--vsix", default=None, help="optional VS Code extension VSIX to bundle")
    args = parser.parse_args()
    output = Path(args.output_dir).resolve()
    if output == ROOT or output == Path(output.anchor):
        raise SystemExit("Refusing to use a filesystem root or repository root as the package output.")
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"Package output directory must be empty: {output}")
    output.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="luma-pyinstaller-"))
    try:
        entry = ROOT / "scripts" / "luma_entry.py"
        command = [
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
            "--onedir", "--console", "--name", "luma",
            "--distpath", str(output), "--workpath", str(work / "work"),
            "--specpath", str(work), "--paths", str(ROOT / "src"),
            "--collect-submodules", "luma", "--exclude-module", "luma.studio",
            "--exclude-module", "luma.studio_launcher",
        ]
        if os.name == "nt":
            app_icon = ROOT / "assets" / "icons" / "luma-app.ico"
            if not app_icon.is_file():
                raise SystemExit(f"Windows application icon is missing: {app_icon}")
            command.extend(["--icon", str(app_icon)])
        command.append(str(entry))
        subprocess.run(command, cwd=ROOT, check=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    package = output / "luma"
    executable = package / ("luma.exe" if os.name == "nt" else "luma")
    if not executable.is_file():
        raise SystemExit(f"PyInstaller did not produce the expected executable: {executable}")

    share = package / "share" / "luma"
    recovery = share / "recovery"
    executable_backup = recovery / "bin" / executable.name
    executable_backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(executable, executable_backup)
    entries: list[dict] = [{
        "path": executable.name,
        "sha256": sha256(executable),
        "recovery": executable_backup.relative_to(package).as_posix(),
    }]
    runtime_target = share / "native" / "runtime"
    docs_target = share / "docs"
    icons_target = share / "icons"
    extension_target = share / "vscode-extension"
    runtime_target.mkdir(parents=True, exist_ok=True)
    docs_target.mkdir(parents=True, exist_ok=True)
    icons_target.mkdir(parents=True, exist_ok=True)

    if os.name == "nt":
        # Brand icon embedded in luma.exe and reused by the installer/shortcuts.
        app_icon_source = ROOT / "assets" / "icons" / "luma-app.ico"
        app_icon_target = icons_target / "luma-app.ico"
        app_icon_backup = recovery / "icons" / "luma-app.ico"
        shutil.copy2(app_icon_source, app_icon_target)
        app_icon_backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(app_icon_source, app_icon_backup)
        entries.append({
            "path": app_icon_target.relative_to(package).as_posix(),
            "sha256": sha256(app_icon_target),
            "recovery": app_icon_backup.relative_to(package).as_posix(),
        })

        # Windows Explorer's .luma document icon remains separate.
        icon_source = ROOT / "assets" / "icons" / "luma-file.ico"
        icon_target = icons_target / "luma-file.ico"
        icon_backup = recovery / "icons" / "luma-file.ico"
        shutil.copy2(icon_source, icon_target)
        icon_backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(icon_source, icon_backup)
        entries.append({
            "path": icon_target.relative_to(package).as_posix(),
            "sha256": sha256(icon_target),
            "recovery": icon_backup.relative_to(package).as_posix(),
        })
    # Embed only the public verification key; the private signing key never enters packages.
    encoded_public_key = os.environ.get("LUMA_RELEASE_PUBLIC_KEY", "").strip()
    if encoded_public_key:
        import base64
        try:
            public_key = base64.b64decode(encoded_public_key, validate=True)
        except Exception as exc:
            raise SystemExit("LUMA_RELEASE_PUBLIC_KEY must be base64-encoded raw Ed25519 public-key bytes.") from exc
        if len(public_key) != 32:
            raise SystemExit("LUMA_RELEASE_PUBLIC_KEY must decode to exactly 32 bytes.")
        key_target = share / "update-public-key.bin"
        key_backup = recovery / "update-public-key.bin"
        key_target.write_bytes(public_key)
        key_backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(key_target, key_backup)
        entries.append({
            "path": key_target.relative_to(package).as_posix(),
            "sha256": sha256(key_target),
            "recovery": key_backup.relative_to(package).as_posix(),
        })

    for name in RUNTIME_FILES:
        source = ROOT / "native" / "runtime" / name
        target = runtime_target / name
        backup = recovery / "native" / "runtime" / name
        shutil.copy2(source, target)
        backup.parent.mkdir(parents=True, exist_ok=True)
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
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, backup)
        entries.append({
            "path": target.relative_to(package).as_posix(),
            "sha256": sha256(target),
            "recovery": backup.relative_to(package).as_posix(),
        })

    vscode = ROOT / "editors" / "vscode"
    shutil.copytree(vscode, extension_target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules", ".git", ".DS_Store", "package-lock.json"))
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

    if os.name == "nt":
        lpm_launcher = package / "lpm.cmd"
        lpm_launcher.write_text('@echo off\r\n"%~dp0luma.exe" package %*\r\n', encoding="utf-8")
    else:
        lpm_launcher = package / "lpm"
        lpm_launcher.write_text('#!/bin/sh\nexec "$(dirname -- "$0")/luma" package "$@"\n', encoding="utf-8")
        lpm_launcher.chmod(0o755)
    lpm_backup = recovery / "launchers" / lpm_launcher.name
    lpm_backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(lpm_launcher, lpm_backup)
    entries.append({
        "path": lpm_launcher.relative_to(package).as_posix(),
        "sha256": sha256(lpm_launcher),
        "recovery": lpm_backup.relative_to(package).as_posix(),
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
        "executable": {"path": executable.name, "sha256": sha256(executable)},
        "files": entries,
    }
    (package / "luma-install.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (package / "INSTALL.txt").write_text(
        "LUMA portable distribution\n\n"
        "Run install.ps1 on Windows or sh install.sh on macOS/Linux.\n"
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
