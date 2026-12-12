# Troubleshooting installation

## luma is not recognized

Open a new terminal after installing. On Windows, confirm that the LUMA installation directory is in the current user's PATH. On macOS/Linux, confirm ~/.local/bin is in PATH and that its luma symlink points to ~/.local/opt/luma/luma (or the custom install directory).

## Run diagnostics

```sh
luma version
luma setup --check
luma doctor
```

The check reports the executable, platform, bundled native runtime sources, managed-file hashes and optional C compiler availability.

## A managed file is missing or damaged

Run `luma setup --repair`. Repair restores manifest-listed files from their local recovery copies after checking their SHA-256 hashes. This includes the LUMA executable, bundled native runtime sources, documentation, LPM launcher and optional VS Code VSIX when those files are present in the package manifest. It does not restore untracked PyInstaller support files or the private Python runtime libraries, and it never changes user configuration or project files. If a bundled Python component is damaged, reinstall from the original verified archive.

## luma build says no C compiler was found

The interpreter can run .luma files without a C compiler. The native build command invokes Clang or GCC and requires one to be installed separately. This is a known distinction in the current architecture.

## LUMA Studio is unavailable

The portable core distribution does not bundle the optional PySide6-based LUMA Studio desktop application. Use the VS Code extension or install the studio extra in a Python development environment.

## macOS security warning

The current macOS archive is not Developer ID signed or notarized. Do not disable Gatekeeper globally. Use only a package obtained from the official repository's successful workflow or a future official release.
## LUMA cannot start, so setup --repair is unavailable

The setup manager runs inside the LUMA executable. If the executable or a required bundled Python runtime component is too damaged for the CLI to start, it cannot repair itself. Download the same official platform archive again, verify its SHA-256 sidecar, extract it, and rerun the installer against the existing LUMA installation. The installer stages and verifies the replacement before activation and keeps the previous managed directory as a rollback backup. Do not manually delete that backup until you have confirmed the replacement works.
