# LUMA distribution architecture

## Portable application

The Phase 24 package uses PyInstaller one-directory mode. The executable and its private Python runtime are distributed together, so ordinary CLI and interpreter use does not depend on a system Python installation.

The package includes the LUMA CLI and LPM package-manager launcher, the C11 runtime, VM and standard-library source files under share/luma/native/runtime, selected documentation, a local recovery copy for managed files, and the optional VS Code extension payload. The current portable package excludes the optional PySide6-based Studio application.

## Installation layout

On Windows, an Inno Setup EXE wraps the same staged PowerShell installer used by the ZIP fallback. It runs with per-user privileges, and its optional PATH, `.luma` association and VS Code tasks are explicit wizard choices. The actual installation, rollback and LUMA-managed uninstaller remain in the shared PowerShell scripts.\n\nDefault per-user locations:

- Windows: %LOCALAPPDATA%\Programs\LUMA
- macOS/Linux: ~/.local/opt/luma
- Unix command link: ~/.local/bin/luma

The install manifest records version, platform, architecture, build commit, and SHA-256 hashes of managed files. The setup manager uses this manifest to check and repair only the explicitly managed payload. It never removes project files or user configuration.

## Build versus run

Running LUMA source uses the bundled interpreter and needs no separately installed Python. Native compilation is a separate capability: luma build generates C and invokes the host's Clang or GCC. The current distribution does not bundle a C compiler.

## Security and update policy

Installer staging verifies local package hashes, refuses unrelated destination directories, and keeps a rollback copy until the new executable passes a startup check. The setup manager never executes a downloaded update. Release SHA-256 files protect against accidental corruption, not malicious replacement; automatic updates remain disabled until signed release metadata and signature verification are implemented.

## Release policy

The packaging workflow creates platform-specific archives and checksum files, tests installation in isolated temporary directories, and uploads CI artifacts. A tagged GitHub Release also includes an unsigned `luma-release.json` inventory after the release job rechecks every archive against its SHA-256 sidecar. A GitHub Release is published only for an explicitly pushed version tag and only after every platform package job succeeds. No stable release is created by a branch or pull-request build.
