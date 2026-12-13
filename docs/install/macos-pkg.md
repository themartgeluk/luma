# macOS PKG installer

## Supported target

The GUI installer is built on macOS 15 for Apple Silicon (arm64). Intel Macs are not currently supported by this installer. The package is a standard macOS Installer package (.pkg) and installs the self-contained LUMA distribution system-wide.

## Install

1. Download the matching luma-version-macOS-ARM64.pkg artifact.
2. Open the .pkg file and follow the Installer steps.
3. Open Terminal and run:

```sh
luma version
luma setup --check
```

The package installs LUMA under /usr/local/lib/luma and creates /usr/local/bin/luma and /usr/local/bin/lpm. Administrator approval is required because these are system-wide locations. No separate Python installation is needed for ordinary LUMA execution. A C compiler is still required for luma build.

The package refuses an unmanaged existing installation directory and unrelated command files or symlinks.

## Uninstall

Run:

```sh
sudo /usr/local/lib/luma/uninstall.sh
```

The uninstaller checks the LUMA installation manifest, removes only command symlinks that still point into the managed LUMA directory, and preserves user configuration and projects.

## Signing and Gatekeeper

The CI-built package is not Developer ID signed or notarized. macOS may display an unidentified-developer warning. Do not bypass security prompts for packages from untrusted sources. Developer ID signing and Apple notarization remain separate release requirements.
