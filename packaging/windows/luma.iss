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
DefaultDirName={localappdata}\Programs\LUMA
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64
Uninstallable=no
OutputDir={#OutputDir}
OutputBaseFilename=luma-{#AppVersion}-Windows-X64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupLogging=yes
CloseApplications=no

[Files]
Source: "{#SourceDir}\*"; DestDir: "{tmp}\LUMA"; Flags: recursesubdirs createallsubdirs ignoreversion

[Tasks]
Name: "path"; Description: "Add LUMA to your current-user PATH"; Flags: unchecked
Name: "associate"; Description: "Associate .luma files with LUMA"; Flags: unchecked
Name: "vscode"; Description: "Install the bundled LUMA VS Code extension if VS Code is available"; Flags: unchecked

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  InstallDir: String;
  ScriptPath: String;
  Params: String;
  PowerShell: String;
  ResultCode: Integer;
  ShowMode: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    InstallDir := GetEnv('LUMA_INSTALL_DIR');
    if InstallDir = '' then
      InstallDir := ExpandConstant('{localappdata}\Programs\LUMA');
    if Pos('"', InstallDir) > 0 then
      RaiseException('The LUMA installation path contains an unsupported quote character.');

    ScriptPath := ExpandConstant('{tmp}\LUMA\install.ps1');
    PowerShell := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
    Params := '-NoProfile -ExecutionPolicy Bypass -File "' + ScriptPath +
      '" -InstallDir "' + InstallDir + '" -Yes -NoPrompt';

    if WizardIsTaskSelected('path') then
      Params := Params + ' -AddToPath';
    if WizardIsTaskSelected('associate') then
      Params := Params + ' -AssociateLumaFiles';
    if WizardIsTaskSelected('vscode') then
      Params := Params + ' -InstallVSCodeExtension';

    if WizardSilent then
      ShowMode := SW_HIDE
    else
      ShowMode := SW_SHOW;

    if not Exec(PowerShell, Params, ExpandConstant('{tmp}\LUMA'),
      ShowMode, ewWaitUntilTerminated, ResultCode) then
      RaiseException('Could not start the LUMA installer script. Check that Windows PowerShell is available.');

    if ResultCode <> 0 then
      RaiseException('LUMA installation failed. The PowerShell installer returned exit code ' + IntToStr(ResultCode) + '.');
  end;
end;
