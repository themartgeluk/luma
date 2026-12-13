# macOS installation

## Supported build

The native graphical installer targets macOS 15 and Apple Silicon (arm64). An Intel x86_64 installer is not currently produced. The standard macOS Installer package (.pkg) is the recommended installation method. A TAR.GZ portable archive remains available as a fallback.

## Install with the PKG

1. Download `luma-<version>-macOS-ARM64.pkg`.
2. Open the package and follow the macOS Installer steps.
3. Open Terminal and run:

```sh
luma version
luma setup --check
```

The PKG installs the self-contained distribution under `/usr/local/lib/luma` and creates `/usr/local/bin/luma` and `/usr/local/bin/lpm`. Administrator approval is required for these system-wide locations. No separate Python installation is needed to run LUMA source. `luma build` still requires a compatible C compiler.

The package refuses unmanaged existing installation directories and unrelated files or symlinks at the command locations.

## Portable TAR.GZ fallback

Extract the archive and run:

```sh
sh install.sh
```

The portable installer defaults to `~/.local/opt/luma` and `~/.local/bin`, does not require administrator rights, and does not edit shell startup files. If needed, add:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

## Uninstall

For the PKG installation, run:

```sh
sudo /usr/local/lib/luma/uninstall-macos.sh
```

For a portable installation, run `luma setup --uninstall` or the bundled `uninstall.sh`. Both uninstall paths preserve user configuration and projects.

## Signing and Gatekeeper

The CI-built PKG is not Developer ID signed or notarized. macOS may display an unidentified-developer warning. Do not bypass security prompts for packages from untrusted sources. Developer ID signing and Apple notarization remain separate release requirements.
