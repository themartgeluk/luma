[CmdletBinding()]
param([string]$InstallDir=(Join-Path $env:LOCALAPPDATA "Programs\LUMA"),[switch]$Yes,[switch]$NoPrompt,[switch]$AddToPath,[switch]$AssociateLumaFiles,[switch]$InstallVSCodeExtension)
$ErrorActionPreference="Stop"
$PackageDir=(Resolve-Path $PSScriptRoot).Path
$InstallDir=[IO.Path]::GetFullPath($InstallDir)
$Stage="$InstallDir.stage-$PID";$Backup="$InstallDir.backup-$PID"
function Confirm-Action([string]$Message){if($NoPrompt){return $false};if($Yes){return $true};return (Read-Host "$Message [y/N]") -match '^(y|yes)
function Verify-Package([string]$Directory){
 $manifestPath=Join-Path $Directory "luma-install.json"
 if(-not(Test-Path -LiteralPath $manifestPath -PathType Leaf)){throw "Missing luma-install.json."}
 $manifest=Get-Content -LiteralPath $manifestPath -Raw|ConvertFrom-Json
 if($manifest.schema -ne 1 -or $manifest.product -ne "LUMA"){throw "Unsupported LUMA package manifest."}
 foreach($item in $manifest.files){
  $target=Join-Path $Directory ([string]$item.path);$recovery=Join-Path $Directory ([string]$item.recovery)
  if(-not(Test-Path -LiteralPath $target -PathType Leaf)){throw "Package file missing: $($item.path)"}
  $hash=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
  if($hash -ne ([string]$item.sha256).ToLowerInvariant()){throw "Checksum mismatch: $($item.path)"}
  if(-not(Test-Path -LiteralPath $recovery -PathType Leaf)){throw "Recovery copy missing: $($item.recovery)"}
  if((Get-FileHash -LiteralPath $recovery -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw "Recovery checksum mismatch: $($item.recovery)"}
 }
 $exe=Join-Path $Directory "luma.exe"
 if(-not(Test-Path -LiteralPath $exe -PathType Leaf)){throw "LUMA executable is missing."}
 if($manifest.executable -and (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -ne ([string]$manifest.executable.sha256).ToLowerInvariant()){throw "LUMA executable checksum mismatch."}
}
if(-not(Test-Path -LiteralPath (Join-Path $PackageDir "luma-install.json"))){throw "Run this script from the extracted LUMA package directory."}
if($InstallDir -eq $PackageDir -or $InstallDir.StartsWith($PackageDir+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw "Installation directory must be outside the extracted package."}
Verify-Package $PackageDir
if(Test-Path -LiteralPath $InstallDir){
 $oldManifest=Join-Path $InstallDir "luma-install.json"
 if(-not(Test-Path -LiteralPath $oldManifest)){throw "Refusing to overwrite an unmanaged directory: $InstallDir"}
 if((Get-Content -LiteralPath $oldManifest -Raw|ConvertFrom-Json).product -ne "LUMA"){throw "Directory is not owned by LUMA."}
}
if(-not(Confirm-Install "Install or upgrade LUMA into $InstallDir?")){Write-Host "Cancelled.";exit 1}
if(Test-Path -LiteralPath $Stage){throw "Staging directory already exists: $Stage"}
New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force|Out-Null
try{
 New-Item -ItemType Directory -Path $Stage|Out-Null
 Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
 Verify-Package $Stage
 & (Join-Path $Stage "luma.exe") setup --check
 if($LASTEXITCODE -ne 0){throw "Staged LUMA health check failed."}
 if(Test-Path -LiteralPath $InstallDir){Move-Item -LiteralPath $InstallDir -Destination $Backup}
 try{
  Move-Item -LiteralPath $Stage -Destination $InstallDir
  & (Join-Path $InstallDir "luma.exe") version
  if($LASTEXITCODE -ne 0){throw "Installed LUMA did not start."}
 }catch{
  if(Test-Path -LiteralPath $InstallDir){Remove-Item -LiteralPath $InstallDir -Recurse -Force}
  if(Test-Path -LiteralPath $Backup){Move-Item -LiteralPath $Backup -Destination $InstallDir}
  throw
 }

}finally{if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Recurse -Force}}
$userPath=[Environment]::GetEnvironmentVariable("Path","User")
$parts=@($userPath -split ";"|Where-Object{$_})
$already=$parts|Where-Object{[IO.Path]::GetFullPath($_).TrimEnd("\") -ieq $InstallDir.TrimEnd("\")}
if($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))){
 if(-not $already){[Environment]::SetEnvironmentVariable("Path",(@($parts)+$InstallDir)-join ";","User");Write-Host "Added LUMA to per-user PATH. Open a new terminal."}
}
if($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")){
 $classes="HKCU:\Software\Classes"
 $extension=Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
 $existingProgId=if($extension){[string]$extension.GetValue("")}else{""}
 if($existingProgId -and $existingProgId -ne "LUMA.SourceFile"){
  Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
 }else{
  New-Item -Path "$classes\.luma" -Force|Out-Null
  Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
 New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force|Out-Null
 Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"'+(Join-Path $InstallDir "luma.exe")+'" "%1"')
 }
}
$vsix=Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue|Select-Object -First 1
if($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))){& code --install-extension $vsix.FullName}
if(Test-Path -LiteralPath $Backup){Write-Host "Previous installation preserved for rollback at $Backup"}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"
}
function Confirm-Install([string]$Message){if($Yes){return $true};if($NoPrompt){return $false};return (Read-Host "$Message [y/N]") -match '^(y|yes)
function Verify-Package([string]$Directory){
 $manifestPath=Join-Path $Directory "luma-install.json"
 if(-not(Test-Path -LiteralPath $manifestPath -PathType Leaf)){throw "Missing luma-install.json."}
 $manifest=Get-Content -LiteralPath $manifestPath -Raw|ConvertFrom-Json
 if($manifest.schema -ne 1 -or $manifest.product -ne "LUMA"){throw "Unsupported LUMA package manifest."}
 foreach($item in $manifest.files){
  $target=Join-Path $Directory ([string]$item.path);$recovery=Join-Path $Directory ([string]$item.recovery)
  if(-not(Test-Path -LiteralPath $target -PathType Leaf)){throw "Package file missing: $($item.path)"}
  $hash=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
  if($hash -ne ([string]$item.sha256).ToLowerInvariant()){throw "Checksum mismatch: $($item.path)"}
  if(-not(Test-Path -LiteralPath $recovery -PathType Leaf)){throw "Recovery copy missing: $($item.recovery)"}
  if((Get-FileHash -LiteralPath $recovery -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw "Recovery checksum mismatch: $($item.recovery)"}
 }
 $exe=Join-Path $Directory "luma.exe"
 if(-not(Test-Path -LiteralPath $exe -PathType Leaf)){throw "LUMA executable is missing."}
 if($manifest.executable -and (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -ne ([string]$manifest.executable.sha256).ToLowerInvariant()){throw "LUMA executable checksum mismatch."}
}
if(-not(Test-Path -LiteralPath (Join-Path $PackageDir "luma-install.json"))){throw "Run this script from the extracted LUMA package directory."}
if($InstallDir -eq $PackageDir -or $InstallDir.StartsWith($PackageDir+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw "Installation directory must be outside the extracted package."}
Verify-Package $PackageDir
if(Test-Path -LiteralPath $InstallDir){
 $oldManifest=Join-Path $InstallDir "luma-install.json"
 if(-not(Test-Path -LiteralPath $oldManifest)){throw "Refusing to overwrite an unmanaged directory: $InstallDir"}
 if((Get-Content -LiteralPath $oldManifest -Raw|ConvertFrom-Json).product -ne "LUMA"){throw "Directory is not owned by LUMA."}
}
if(-not(Confirm-Action "Install or upgrade LUMA into $InstallDir?")){Write-Host "Cancelled.";exit 1}
if(Test-Path -LiteralPath $Stage){throw "Staging directory already exists: $Stage"}
New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force|Out-Null
try{
 New-Item -ItemType Directory -Path $Stage|Out-Null
 Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
 Verify-Package $Stage
 & (Join-Path $Stage "luma.exe") setup --check
 if($LASTEXITCODE -ne 0){throw "Staged LUMA health check failed."}
 if(Test-Path -LiteralPath $InstallDir){Move-Item -LiteralPath $InstallDir -Destination $Backup}
 try{
  Move-Item -LiteralPath $Stage -Destination $InstallDir
  & (Join-Path $InstallDir "luma.exe") version
  if($LASTEXITCODE -ne 0){throw "Installed LUMA did not start."}
 }catch{
  if(Test-Path -LiteralPath $InstallDir){Remove-Item -LiteralPath $InstallDir -Recurse -Force}
  if(Test-Path -LiteralPath $Backup){Move-Item -LiteralPath $Backup -Destination $InstallDir}
  throw
 }

}finally{if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Recurse -Force}}
$userPath=[Environment]::GetEnvironmentVariable("Path","User")
$parts=@($userPath -split ";"|Where-Object{$_})
$already=$parts|Where-Object{[IO.Path]::GetFullPath($_).TrimEnd("\") -ieq $InstallDir.TrimEnd("\")}
if($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))){
 if(-not $already){[Environment]::SetEnvironmentVariable("Path",(@($parts)+$InstallDir)-join ";","User");Write-Host "Added LUMA to per-user PATH. Open a new terminal."}
}
if($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")){
 $classes="HKCU:\Software\Classes"
 $extension=Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
 $existingProgId=if($extension){[string]$extension.GetValue("")}else{""}
 if($existingProgId -and $existingProgId -ne "LUMA.SourceFile"){
  Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
 }else{
  New-Item -Path "$classes\.luma" -Force|Out-Null
  Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
 New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force|Out-Null
 Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"'+(Join-Path $InstallDir "luma.exe")+'" "%1"')
 }
}
$vsix=Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue|Select-Object -First 1
if($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and (Confirm-Action "Install the bundled LUMA VS Code extension?")){& code --install-extension $vsix.FullName}
if(Test-Path -LiteralPath $Backup){Write-Host "Previous installation preserved for rollback at $Backup"}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"
}
function Verify-Package([string]$Directory){
 $manifestPath=Join-Path $Directory "luma-install.json"
 if(-not(Test-Path -LiteralPath $manifestPath -PathType Leaf)){throw "Missing luma-install.json."}
 $manifest=Get-Content -LiteralPath $manifestPath -Raw|ConvertFrom-Json
 if($manifest.schema -ne 1 -or $manifest.product -ne "LUMA"){throw "Unsupported LUMA package manifest."}
 foreach($item in $manifest.files){
  $target=Join-Path $Directory ([string]$item.path);$recovery=Join-Path $Directory ([string]$item.recovery)
  if(-not(Test-Path -LiteralPath $target -PathType Leaf)){throw "Package file missing: $($item.path)"}
  $hash=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
  if($hash -ne ([string]$item.sha256).ToLowerInvariant()){throw "Checksum mismatch: $($item.path)"}
  if(-not(Test-Path -LiteralPath $recovery -PathType Leaf)){throw "Recovery copy missing: $($item.recovery)"}
  if((Get-FileHash -LiteralPath $recovery -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw "Recovery checksum mismatch: $($item.recovery)"}
 }
 $exe=Join-Path $Directory "luma.exe"
 if(-not(Test-Path -LiteralPath $exe -PathType Leaf)){throw "LUMA executable is missing."}
 if($manifest.executable -and (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -ne ([string]$manifest.executable.sha256).ToLowerInvariant()){throw "LUMA executable checksum mismatch."}
}
if(-not(Test-Path -LiteralPath (Join-Path $PackageDir "luma-install.json"))){throw "Run this script from the extracted LUMA package directory."}
if($InstallDir -eq $PackageDir -or $InstallDir.StartsWith($PackageDir+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw "Installation directory must be outside the extracted package."}
Verify-Package $PackageDir
if(Test-Path -LiteralPath $InstallDir){
 $oldManifest=Join-Path $InstallDir "luma-install.json"
 if(-not(Test-Path -LiteralPath $oldManifest)){throw "Refusing to overwrite an unmanaged directory: $InstallDir"}
 if((Get-Content -LiteralPath $oldManifest -Raw|ConvertFrom-Json).product -ne "LUMA"){throw "Directory is not owned by LUMA."}
}
if(-not(Confirm-Action "Install or upgrade LUMA into $InstallDir?")){Write-Host "Cancelled.";exit 1}
if(Test-Path -LiteralPath $Stage){throw "Staging directory already exists: $Stage"}
New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force|Out-Null
try{
 New-Item -ItemType Directory -Path $Stage|Out-Null
 Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
 Verify-Package $Stage
 & (Join-Path $Stage "luma.exe") setup --check
 if($LASTEXITCODE -ne 0){throw "Staged LUMA health check failed."}
 if(Test-Path -LiteralPath $InstallDir){Move-Item -LiteralPath $InstallDir -Destination $Backup}
 try{
  Move-Item -LiteralPath $Stage -Destination $InstallDir
  & (Join-Path $InstallDir "luma.exe") version
  if($LASTEXITCODE -ne 0){throw "Installed LUMA did not start."}
 }catch{
  if(Test-Path -LiteralPath $InstallDir){Remove-Item -LiteralPath $InstallDir -Recurse -Force}
  if(Test-Path -LiteralPath $Backup){Move-Item -LiteralPath $Backup -Destination $InstallDir}
  throw
 }

}finally{if(Test-Path -LiteralPath $Stage){Remove-Item -LiteralPath $Stage -Recurse -Force}}
$userPath=[Environment]::GetEnvironmentVariable("Path","User")
$parts=@($userPath -split ";"|Where-Object{$_})
$already=$parts|Where-Object{[IO.Path]::GetFullPath($_).TrimEnd("\") -ieq $InstallDir.TrimEnd("\")}
if($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))){
 if(-not $already){[Environment]::SetEnvironmentVariable("Path",(@($parts)+$InstallDir)-join ";","User");Write-Host "Added LUMA to per-user PATH. Open a new terminal."}
}
if($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")){
 $classes="HKCU:\Software\Classes"
 $extension=Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
 $existingProgId=if($extension){[string]$extension.GetValue("")}else{""}
 if($existingProgId -and $existingProgId -ne "LUMA.SourceFile"){
  Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
 }else{
  New-Item -Path "$classes\.luma" -Force|Out-Null
  Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
 New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force|Out-Null
 Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"'+(Join-Path $InstallDir "luma.exe")+'" "%1"')
 }
}
$vsix=Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue|Select-Object -First 1
if($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and (Confirm-Action "Install the bundled LUMA VS Code extension?")){& code --install-extension $vsix.FullName}
if(Test-Path -LiteralPath $Backup){Write-Host "Previous installation preserved for rollback at $Backup"}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"
