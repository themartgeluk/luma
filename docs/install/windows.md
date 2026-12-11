# Windows installation

## Requirements and package

The Phase 24 workflow targets Windows x64. The distribution is a ZIP containing a self-contained PyInstaller folder and install.ps1 / uninstall.ps1 scripts. It is not an MSI.

Extract the ZIP, then run PowerShell in the extracted directory:

```powershell
.\install.ps1
```

The default location is %LOCALAPPDATA%\Programs\LUMA. Administrator privileges are not required. The installer verifies SHA-256 hashes for managed runtime/documentation files, stages the new installation, runs its health check, and only then swaps it into place. If activation fails, it attempts to restore the previous managed installation.

The installer asks before adding LUMA to the current user's PATH and before registering .luma files. Both operations are scoped to the current user. Use -AddToPath or -AssociateLumaFiles to opt in from a scripted installation. The -Yes switch confirms all installer prompts, including optional PATH and file-association changes.

```powershell
.\install.ps1 -InstallDir "$env:LOCALAPPDATA\Programs\LUMA" -AddToPath
```

Open a new terminal after a PATH change. Then run luma version and luma hello.luma.

## VS Code

If a VSIX is bundled and the code command is available, the installer offers to install the LUMA extension. Otherwise install a VSIX manually using:

```powershell
code --install-extension .\luma-language-support.vsix
```

## Remove

Use luma setup --uninstall and type the confirmation phrase, or run uninstall.ps1 from the installation directory. The uninstaller removes only the LUMA installation, its exact PATH entry, and the .luma association if that association still points to this installation. It preserves user configuration and projects.
