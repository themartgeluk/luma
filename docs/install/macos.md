# macOS installation

## Supported build

The Phase 24 packaging workflow targets Apple Silicon using the macOS 15 runner. An Intel x86_64 package is not currently produced. Do not run the ARM64 executable through Rosetta and assume it is a supported native Intel distribution.

## Install

Extract the TAR.GZ archive and run:

```sh
sh install.sh
```

The default install directory is ~/.local/opt/luma. The installer creates command symlinks at ~/.local/bin/luma and ~/.local/bin/lpm. Set `LUMA_INSTALL_DIR` and/or `LUMA_BIN_DIR` before running `sh install.sh` to choose custom locations. Use `sh install.sh --help` for options or `sh install.sh --yes` to skip the confirmation prompt. The installer does not edit shell startup files; if ~/.local/bin is not already on PATH, add:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

Open a new terminal and run luma version, luma setup --check, then luma hello.luma.

The package includes the interpreter's Python runtime and native runtime source files. A separate Python installation is not needed to run LUMA source. luma build still requires a compatible C compiler.

## Gatekeeper and signing

Phase 24 does not claim Developer ID signing or notarization. A downloaded unsigned build may be subject to macOS Gatekeeper warnings. Do not bypass security prompts for an artifact whose origin you cannot verify. Signed and notarized distribution remains a release blocker.

## Remove

Run luma setup --uninstall and confirm, or run uninstall.sh from the installed application directory. It removes the LUMA symlink if it still points into this installation and removes the application directory. User configuration and projects are preserved.
