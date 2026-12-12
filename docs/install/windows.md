# Windows installation

## Requirements and package

The Phase 24 workflow targets Windows x64. The preferred download is an Inno Setup `.exe` installer; a ZIP containing the same self-contained PyInstaller folder and PowerShell scripts is also provided as a fallback. It is not an MSI.

Run `luma-<version>-Windows-X64-setup.exe` and follow its per-user setup wizard (the exact filename includes the packaged version). The default destination is `%LOCALAPPDATA%\\Programs\\LUMA`. PATH and `.luma` association are optional, unchecked tasks; select them only if you want LUMA available from a new terminal or want Windows to open `.luma` files with LUMA. The VS Code extension is offered only when the task is selected and VS Code is available. The installer does not require administrator privileges.

For the ZIP fallback, extract it, then run PowerShell in the extracted directory:

```powershell
.\install.ps1
```

The default location is %LOCALAPPDATA%\Programs\LUMA. Administrator privileges are not required. The installer verifies SHA-256 hashes for managed runtime/documentation files, stages the new installation, runs its health check, and only then swaps it into place. If activation fails, it attempts to restore the previous managed installation.

For the ZIP fallback, the PowerShell installer asks before adding LUMA to the current user's PATH or registering .luma files. Both operations are scoped to the current user. Use -AddToPath or -AssociateLumaFiles to opt in from a scripted installation. The -Yes switch confirms prompts; combine it with -NoPrompt to suppress optional prompts unless the corresponding switch is supplied. The EXE wizard exposes these choices as unchecked tasks.

```powershell
.\install.ps1 -InstallDir "$env:LOCALAPPDATA\Programs\LUMA" -AddToPath
```

Open a new terminal after a PATH change. Then run luma version and luma hello.luma.

## VS Code

If a VSIX is bundled and the `code` command is available, the installer offers to install the LUMA extension. The standalone VSIX is also published as a separate workflow artifact; if you download it, install it with:

```powershell
code --install-extension .\luma-language-support.vsix
```

## Remove

Use luma setup --uninstall and type the confirmation phrase, or run uninstall.ps1 from the installation directory. The uninstaller removes only the LUMA installation, its exact PATH entry, and the .luma association if that association still points to this installation. It preserves user configuration and projects.
