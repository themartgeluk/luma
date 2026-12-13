#!/usr/bin/env python3
"""Build a self-contained macOS LUMA Studio .app from a portable CLI runtime."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str]) -> None:
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-dir", required=True, help="Built portable LUMA distribution directory")
    parser.add_argument("--output-dir", default="dist/studio")
    parser.add_argument("--icon", required=True, help="macOS .icns icon")
    args = parser.parse_args()

    runtime = Path(args.runtime_dir).resolve()
    output = Path(args.output_dir).resolve()
    icon = Path(args.icon).resolve()
    if not (runtime / "luma").is_file() or not (runtime / "lpm").is_file():
        raise SystemExit("Runtime directory must contain the portable luma and lpm launchers.")
    if not icon.is_file() or icon.suffix.lower() != ".icns":
        raise SystemExit("A generated macOS .icns icon is required.")
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)

    work = output / "pyinstaller-work"
    entry = ROOT / "scripts" / "luma_studio_entry.py"
    run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--windowed", "--onedir", "--name", "LUMA Studio",
        "--osx-bundle-identifier", "dev.luma.studio",
        "--icon", str(icon), "--distpath", str(output),
        "--workpath", str(work / "work"), "--specpath", str(work),
        "--paths", str(ROOT / "src"),
        "--collect-all", "PySide6",
        "--hidden-import", "luma.studio",
        str(entry),
    ])

    app = output / "LUMA Studio.app"
    resources = app / "Contents" / "Resources"
    if not (resources / "qt.conf").exists() and not app.is_dir():
        raise SystemExit("PyInstaller did not create the LUMA Studio.app bundle.")
    runtime_target = resources / "luma-runtime"
    shutil.copytree(runtime, runtime_target, ignore=shutil.ignore_patterns(
        "install.sh", "uninstall.sh", "uninstall-macos.sh", "INSTALL.txt",
        "luma-install.json", "recovery",
    ))
    docs_source = ROOT / "docs"
    shutil.copytree(docs_source, resources / "docs", ignore=shutil.ignore_patterns(
        ".git", "__pycache__", "*.pyc",
    ))
    (resources / "LUMA-APP-INFO.txt").write_text(
        "LUMA Studio is the standalone desktop IDE for the LUMA language.\n"
        "The LUMA command-line runtime is bundled in this application.\n",
        encoding="utf-8",
    )
    executable = app / "Contents" / "MacOS" / "LUMA Studio"
    if not executable.is_file():
        raise SystemExit("The app's main executable is missing.")
    print(f"Built standalone app: {app}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
