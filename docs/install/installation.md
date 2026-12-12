# Installing LUMA

LUMA's portable distributions bundle the Python runtime used internally by the interpreter and CLI. Users do not need to install Python separately to run ordinary `.luma` source files.

## Choose a package

Download the package for your operating system and CPU architecture from a successful LUMA packaging workflow artifact or an official GitHub Release when one is published.

- Windows x64: Inno Setup `.exe` installer (recommended), with a ZIP/PowerShell fallback.
- macOS Apple Silicon: TAR.GZ with a per-user shell installer.
- Linux x86_64: TAR.GZ with a per-user shell installer.

These are not MSI, PKG, DEB or RPM packages. See the [supported platform matrix](supported-platforms.md) for tested runner versions and architecture limitations.

## Install

**Windows:** run the versioned `luma-<version>-Windows-X64-setup.exe` and follow the setup wizard. PATH and `.luma` file association are optional. Administrator privileges are not required. If you prefer the ZIP fallback, extract it, open PowerShell in the extracted directory, and run:

```powershell
.\\install.ps1
```

See the [Windows installation guide](windows.md) for custom paths, optional integration, repair and uninstall instructions.

**macOS/Linux:** extract the TAR.GZ, open a terminal in the extracted directory, and run:

```sh
sh install.sh
```

The installer uses a per-user destination by default and does not silently edit shell startup files. See the [macOS guide](macos.md) or [Linux guide](linux.md) for platform-specific details.

## Verify the installation

Open a new terminal after installation and run:

```sh
luma version
luma setup --check
lpm --help
```

Create `hello.luma`:

```luma
say "Hello from LUMA"
```

Run it with:

```sh
luma hello.luma
```

The portable CLI bundles Python, so the interpreter does not require a separate Python installation. The native build command is different: `luma build` invokes a system C compiler (Clang or GCC), which is an optional developer prerequisite.

## Configuration and projects

User configuration is kept outside the application directory. Uninstalling LUMA preserves configuration and project files.
