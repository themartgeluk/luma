# Uninstalling LUMA

For a portable distribution, run:

```sh
luma setup --uninstall
```

Type UNINSTALL LUMA when prompted. Alternatively run uninstall.ps1 on Windows or uninstall.sh on macOS/Linux from the installation directory; both direct scripts also require the same confirmation phrase unless launched by the already-confirmed setup manager.

The Windows uninstaller removes the current-user PATH entry and removes the `.luma` association only if it still references the LUMA executable being removed. The Unix uninstaller removes the `luma` and `lpm` command links only when they still point into the LUMA installation; unrelated files and links are left untouched.

The current application directory is removed. Previous-version backup directories created by successful upgrades are retained and must be reviewed and removed manually if no longer needed. User configuration is intentionally preserved:

- Windows: %APPDATA%\LUMA
- macOS: ~/Library/Application Support/LUMA
- Linux: $XDG_CONFIG_HOME/luma or ~/.config/luma

LUMA projects and files outside the installation directory are never searched for or deleted.

For a Python/pip installation, use the same Python environment's package manager, for example python -m pip uninstall luma-lang. A source checkout is not removed by the setup manager.
