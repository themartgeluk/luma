#ifndef AppVersion
  #define AppVersion "1.2.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\dist\package\luma"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\dist"
#endif

[Setup]
AppId={{B1A8E3B2-4F6A-4C70-9A2D-7F4B6D7E21C4}
AppName=LUMA
AppVersion={#AppVersion}
AppPublisher=LUMA contributors
SetupIconFile={#SourceDir}\\share\\luma\\icons\\luma-app.ico
UninstallDisplayIcon={app}\\luma.exe
DefaultDirName={localappdata}\Programs\LUMA
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
Uninstallable=yes
OutputDir={#OutputDir}
OutputBaseFilename=luma-{#AppVersion}-Windows-X64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupLogging=yes
CloseApplications=no

[Files]
Source: "{#SourceDir}\*"; DestDir: "{tmp}\LUMA"; Excludes: "luma-install.json"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#SourceDir}\luma-install.json"; DestDir: "{tmp}\LUMA"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\\LUMA"; Filename: "{app}\\luma.exe"; WorkingDir: "{app}"; IconFilename: "{app}\\share\\luma\\icons\\luma-app.ico"
Name: "{autodesktop}\\LUMA"; Filename: "{app}\\luma.exe"; WorkingDir: "{app}"; IconFilename: "{app}\\share\\luma\\icons\\luma-app.ico"; Tasks: desktopicon

[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\uninstall.ps1"" -Confirmed -KeepInstallDirectory"; Flags: runhidden waituntilterminated; RunOnceId: "LumaRevertOwnedSettings"

[Tasks]
Name: "path"; Description: "Add LUMA to your current-user PATH"; Flags: unchecked
Name: "associate"; Description: "Associate .luma files with LUMA"; Flags: unchecked
Name: "vscode"; Description: "Install the bundled LUMA VS Code extension if VS Code is available"; Flags: unchecked
Name: "desktopicon"; Description: "Create a LUMA shortcut on the desktop"; Flags: unchecked

[Code]
function GetFileAttributes(lpFileName: string): Cardinal;
  external 'GetFileAttributesW@kernel32.dll stdcall';

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Attributes: Cardinal;
begin
  Result := '';
  if DirExists(ExpandConstant('{app}')) then
  begin
    Attributes := GetFileAttributes(ExpandConstant('{app}'));
    if (Attributes <> $FFFFFFFF) and ((Attributes and $400) <> 0) then
      Result := 'The selected LUMA installation directory is a symbolic link or junction. Choose a normal directory instead.';
  end;
end;

procedure InstallLuma;
var
  InstallDir: String;
  ScriptPath: String;
  Params: String;
  PowerShell: String;
  ResultCode: Integer;
  ShowMode: Integer;
begin
  InstallDir := ExpandConstant('{app}');
  if Pos('"', InstallDir) > 0 then
    RaiseException('The LUMA installation path contains an unsupported quote character.');

  ScriptPath := ExpandConstant('{tmp}\LUMA\install.ps1');
  if not FileExists(ScriptPath) then
    RaiseException('The packaged LUMA PowerShell installer was not extracted.');

  PowerShell := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
  Params := '-NoProfile -ExecutionPolicy Bypass -File "' + ScriptPath +
    '" -InstallDir "' + InstallDir + '" -Yes -NoPrompt -FromInnoSetup' +
    ' -LogPath "' + ExpandConstant('{localappdata}\Temp\luma-inno-installer.log') + '"';

  if WizardIsTaskSelected('path') then
    Params := Params + ' -AddToPath';
  if WizardIsTaskSelected('associate') then
    Params := Params + ' -AssociateLumaFiles';
  if WizardIsTaskSelected('vscode') then
    Params := Params + ' -InstallVSCodeExtension';

  { Keep the PowerShell implementation window hidden; the Inno wizard
    remains the only user-facing installer UI and reports failures itself. }
  ShowMode := SW_HIDE;

  if not Exec(PowerShell, Params, ExpandConstant('{tmp}\LUMA'),
    ShowMode, ewWaitUntilTerminated, ResultCode) then
    RaiseException('Could not start the LUMA installer script. Check that Windows PowerShell is available.');

  if ResultCode <> 0 then
    RaiseException('LUMA installation failed. The PowerShell installer returned exit code ' + IntToStr(ResultCode) + '.');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    Log('LUMA installer callback reached ssPostInstall.');
    Log('Starting staged LUMA installation from temporary package directory.');
    InstallLuma;
    Log('Staged LUMA installation completed successfully.');
  end;
end;
