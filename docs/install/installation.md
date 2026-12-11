# Installing LUMA

LUMA's portable distributions bundle the Python runtime used internally by the interpreter and CLI. Users do not need to install Python or a development toolchain to run ordinary .luma source files.

## Choose a package

Download the portable archive for your operating system and CPU architecture from a successful LUMA packaging workflow artifact or an official GitHub Release when one is published. Do not use artifacts from failed or incomplete workflows.

- Windows x64: Inno Setup EXE installer, plus a ZIP with a PowerShell per-user installer.
- macOS Apple Silicon: TAR.GZ with a per-user shell installer.
- Linux x86_64: TAR.GZ with a per-user shell installer.

These are portable archive installers, not MSI, PKG, DEB or RPM packages. The installer scripts stage and verify a new copy before replacing an existing LUMA-managed installation.

## Install

Extract the archive, open a terminal in the extracted directory, then run install.ps1 on Windows or sh install.sh on macOS/Linux. The default destination is per-user and does not require administrator privileges.

After installation, open a new terminal and run:

```sh
luma version
luma setup --check
lpm --help
```

Create hello.luma:

```luma
say "Hello from LUMA"
```

Run it with:

```sh
luma hello.luma
```

The portable CLI bundles Python, so the interpreter does not require a separate Python installation. The native build command is different: luma build invokes a system C compiler (Clang or GCC), which is an optional developer prerequisite.

## Configuration and projects

The installer does not change shell startup files. On Unix, it creates a symlink in ~/.local/bin and prints a PATH instruction if needed. On Windows, adding the installation directory to the per-user PATH is offered as an explicit installer choice.

User configuration is kept outside the application directory. Uninstalling LUMA preserves configuration and project files.
