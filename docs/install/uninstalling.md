# Uninstalling LUMA

For a portable distribution, run:

```sh
luma setup --uninstall
```

Type UNINSTALL LUMA when prompted. Alternatively run uninstall.ps1 on Windows or uninstall.sh on macOS/Linux from the installation directory.

The Windows uninstaller removes the current-user PATH entry and removes the .luma association only if it still references the LUMA executable being removed. The Unix uninstaller removes ~/.local/bin/luma only if it still points into the LUMA installation.

The application directory is removed. User configuration is intentionally preserved:

- Windows: %APPDATA%\LUMA
- macOS: ~/Library/Application Support/LUMA
- Linux: $XDG_CONFIG_HOME/luma or ~/.config/luma

LUMA projects and files outside the installation directory are never searched for or deleted.

For a Python/pip installation, use the same Python environment's package manager, for example python -m pip uninstall luma-lang. A source checkout is not removed by the setup manager.
