# LUMA Studio for macOS

LUMA Studio is a standalone native macOS desktop application built with Qt/PySide6. The app bundle includes its own Python/Qt application runtime, the portable LUMA command-line engine, package manager, and documentation. A separate Python installation or system-wide LUMA CLI installation is not required.

## Install

1. Download the `luma-studio-VERSION-macOS-ARM64.pkg` installer.
2. Open it and follow the macOS Installer prompts. It installs **LUMA Studio.app** in `/Applications`.
3. Open Launchpad or Applications and start **LUMA Studio**.

The app is currently built for Apple Silicon (arm64). Intel Macs are not supported by this build.

## App archive

The matching `.dmg` and `.zip` contain the same app bundle for manual installation. Drag **LUMA Studio.app** to Applications when using the DMG.

## CLI compatibility

The standalone GUI bundles the LUMA engine and package manager for its own Run, Check, Debug, language-server and project-template features. It does not replace or remove an existing terminal installation of `luma` or `lpm`.

## Security and signing

CI artifacts are not Developer ID signed or notarized unless a later release explicitly says so. macOS may warn that the developer cannot be verified. Do not bypass security prompts for packages from untrusted sources. Apple Developer ID signing and notarization require separate Apple credentials and are not claimed by this build.
