# Windows installation

## Requirements and package

The Phase 24 workflow targets Windows x64. The preferred download is an Inno Setup `.exe` installer; a ZIP containing the same self-contained PyInstaller folder and PowerShell scripts is also provided as a fallback. It is not an MSI.

Run `luma-<version>-Windows-X64-setup.exe` and follow its per-user setup wizard (the exact filename includes the packaged version). The installer, installed `luma.exe` and Start menu shortcut use their default Windows executable icon for now. A custom LUMA application icon will be added in a follow-up change. A Start menu shortcut is created automatically; the desktop shortcut is optional and unchecked by default. The default destination is `%LOCALAPPDATA%\Programs\LUMA`. PATH and `.luma` association are optional, unchecked tasks; select them only if you want LUMA available from a new terminal or want Windows to open `.luma` files with LUMA. The VS Code extension is offered only when the task is selected and VS Code is available. The optional desktop shortcut can be selected in the wizard. The installer does not require administrator privileges.

For the ZIP fallback, extract it, then run PowerShell in the extracted directory:

```powershell
.\install.ps1
```

The default location is `%LOCALAPPDATA%\Programs\LUMA`. Administrator privileges are not required. The installer validates the package manifest and SHA-256 hashes for the executable, launcher, native runtime, documentation and any bundled VS Code package, including their recovery copies. It stages the new installation, runs its health check, and only then swaps it into place. If activation fails, it attempts to restore the previous managed installation.

For the ZIP fallback, the PowerShell installer asks before adding LUMA to the current user's PATH or registering .luma files. Both operations are scoped to the current user. Use -AddToPath or -AssociateLumaFiles to opt in from a scripted installation. The -Yes switch confirms the installation; combine it with -NoPrompt to suppress optional prompts unless the corresponding switch is supplied. The EXE wizard exposes these choices as unchecked tasks.

The installer records whether it created the PATH entry and whether it owns the file association. If a previously managed PATH entry has been removed before a later reinstall, that reinstall clears the old ownership flag; a subsequent uninstall will not remove a PATH entry that the user independently adds afterward. Existing .luma associations belonging to another editor are never overwritten. When the optional association is enabled, every .luma source file uses the supplied LUMA document icon from `share\\luma\\icons\\luma-file.ico` through the `LUMA.SourceFile\\DefaultIcon` registration; this is a file-type icon, not the setup or executable icon. The icon is a manifest-managed payload file so upgrades preserve it. The installer and uninstaller notify Windows when the per-user PATH changes. The uninstaller checks the exact registered command before removing an association, and it leaves PATH and association settings alone if its ownership state cannot be read safely.

The PowerShell installer validates the package manifest and SHA-256 digests before staging, rejects packages containing symbolic links or junctions, rejects unmanaged install directories and reparse-point destinations, health-checks the staged executable, and retains the previous managed installation if activation fails.

```powershell
.\install.ps1 -InstallDir "$env:LOCALAPPDATA\Programs\LUMA" -AddToPath
```

The installer broadcasts the PATH change to Windows so Explorer can refresh its environment. Open a new terminal after installation. Run `luma` to open the interactive prompt, or `luma version` and `luma hello.luma` to use the CLI and run a file. The interactive prompt keeps variables and functions available during the session; use `:help` and `:quit` inside it.

## VS Code

If a VSIX is bundled and the `code` command is available, the installer offers to install the LUMA extension. The standalone VSIX is also published as a separate workflow artifact; if you download it, install it with:

```powershell
code --install-extension .\luma-language-support.vsix
```

## Remove

Use luma setup --uninstall and type the confirmation phrase, or run uninstall.ps1 from the installation directory. The uninstaller verifies the LUMA installation manifest and refuses to schedule deletion from an unmanaged directory or through a junction. It removes only the LUMA installation, its exact PATH entry, and the .luma association if that association still points to this installation. It preserves user configuration and projects.
