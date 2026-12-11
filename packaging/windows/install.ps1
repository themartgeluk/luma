[CmdletBinding()]
param(
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA "Programs\LUMA"),
    [switch]$Yes,
    [switch]$NoPrompt,
    [switch]$AddToPath,
    [switch]$AssociateLumaFiles,
    [switch]$InstallVSCodeExtension,
    [switch]$FromInnoSetup
)

$ErrorActionPreference = "Stop"
$PackageDir = (Resolve-Path $PSScriptRoot).Path
$InstallDir = [IO.Path]::GetFullPath($InstallDir)
$Stage = "$InstallDir.stage-$PID"
$Backup = "$InstallDir.backup-$PID"

function Confirm-Action([string]$Message) {
    if ($NoPrompt) { return $false }
    if ($Yes) { return $true }
    return (Read-Host "$Message [y/N]") -match '^(y|yes)$'
}

function Confirm-Install([string]$Message) {
    if ($Yes) { return $true }
    if ($NoPrompt) { return $false }
    return (Read-Host "$Message [y/N]") -match '^(y|yes)$'
}

function Get-ContainedPackagePath([string]$Directory, [string]$RelativePath) {
    if ([string]::IsNullOrWhiteSpace($RelativePath) -or
        [IO.Path]::IsPathRooted($RelativePath) -or
        $RelativePath -match '(^|[\\/])\.\.([\\/]|$)' -or
        $RelativePath -match '^[A-Za-z]:') {
        throw "Unsafe package manifest path: $RelativePath"
    }

    $root = [IO.Path]::GetFullPath($Directory).TrimEnd('\') + '\'
    $candidate = [IO.Path]::GetFullPath((Join-Path $Directory $RelativePath))
    if (-not $candidate.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Package path escapes its root: $RelativePath"
    }
    return $candidate
}

function Verify-Package([string]$Directory) {
    $manifestPath = Join-Path $Directory "luma-install.json"
    if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
        throw "Missing luma-install.json."
    }

    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if ($manifest.schema -ne 1 -or $manifest.product -ne "LUMA" -or -not $manifest.files) {
        throw "Unsupported or incomplete LUMA package manifest."
    }

    foreach ($item in $manifest.files) {
        if ($item.sha256 -notmatch '^[0-9a-fA-F]{64}$') {
            throw "Invalid SHA-256 digest for package file: $($item.path)"
        }
        $target = Get-ContainedPackagePath $Directory ([string]$item.path)
        $recovery = Get-ContainedPackagePath $Directory ([string]$item.recovery)

        if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
            throw "Package file missing: $($item.path)"
        }
        $hash = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($hash -ne ([string]$item.sha256).ToLowerInvariant()) {
            throw "Checksum mismatch: $($item.path)"
        }
        if (-not (Test-Path -LiteralPath $recovery -PathType Leaf)) {
            throw "Recovery copy missing: $($item.recovery)"
        }
        if ((Get-FileHash -LiteralPath $recovery -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash) {
            throw "Recovery checksum mismatch: $($item.recovery)"
        }
    }

    $exe = Join-Path $Directory "luma.exe"
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) {
        throw "LUMA executable is missing."
    }
    if ($manifest.executable -and
        (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -ne
        ([string]$manifest.executable.sha256).ToLowerInvariant()) {
        throw "LUMA executable checksum mismatch."
    }
}

if (-not (Test-Path -LiteralPath (Join-Path $PackageDir "luma-install.json"))) {
    throw "Run this script from the extracted LUMA package directory."
}
if ($InstallDir -eq $PackageDir -or
    $InstallDir.StartsWith($PackageDir + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Installation directory must be outside the extracted package."
}

Verify-Package $PackageDir

$hadManagedInstall = $false
$innoUninstallerFiles = @()
if (Test-Path -LiteralPath $InstallDir) {
    $oldManifest = Join-Path $InstallDir "luma-install.json"
    if (-not (Test-Path -LiteralPath $oldManifest)) {
        if (-not $FromInnoSetup) {
            throw "Refusing to overwrite an unmanaged directory: $InstallDir"
        }
        # Inno Setup creates its own uninstall registration files in {app}
        # before the post-install callback runs. Accept only those known files.
        $existingEntries = @(Get-ChildItem -LiteralPath $InstallDir -Force)
        $unexpectedEntries = @($existingEntries | Where-Object {
            $_.PSIsContainer -or $_.Name -notmatch '^unins\d{3}\.(exe|dat|msg)$'
        })
        if ($unexpectedEntries.Count -gt 0) {
            throw "Refusing to overwrite a non-empty unmanaged directory created at the Inno Setup destination: $InstallDir"
        }
        $innoUninstallerFiles = @($existingEntries | Where-Object { -not $_.PSIsContainer })
    }
    else {
        if ((Get-Content -LiteralPath $oldManifest -Raw | ConvertFrom-Json).product -ne "LUMA") {
            throw "Directory is not owned by LUMA."
        }
        $hadManagedInstall = $true
        if ($FromInnoSetup) {
            $innoUninstallerFiles = @(Get-ChildItem -LiteralPath $InstallDir -File -Force | Where-Object {
                $_.Name -match '^unins\d{3}\.(exe|dat|msg)
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        foreach ($uninstallerFile in $innoUninstallerFiles) {
            Copy-Item -LiteralPath (Join-Path $Backup $uninstallerFile.Name) -Destination (Join-Path $InstallDir $uninstallerFile.Name) -Force
        }
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    if ($FromInnoSetup -and -not $hadManagedInstall) {
        Remove-Item -LiteralPath $Backup -Recurse -Force
    }
    else {
        Write-Host "Previous installation preserved for rollback at $Backup"
    }
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

        } | Where-Object { -not $_ })
        $unexpectedEntries = @($existingEntries | Where-Object {
            $_.PSIsContainer -or $_.Name -notmatch '^unins\d{3}\.(exe|dat|msg)

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    Write-Host "Previous installation preserved for rollback at $Backup"
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

        })
        if ($unexpectedEntries.Count -gt 0) {
            throw "Refusing to overwrite a non-empty unmanaged directory created at the Inno Setup destination: $InstallDir"
        }
        $innoUninstallerFiles = @($existingEntries | Where-Object { -not $_.PSIsContainer })
    }
    else {
        if ((Get-Content -LiteralPath $oldManifest -Raw | ConvertFrom-Json).product -ne "LUMA") {
            throw "Directory is not owned by LUMA."
        }
        $hadManagedInstall = $true
    }
}

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    Write-Host "Previous installation preserved for rollback at $Backup"
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

            })
        }
    }
}

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        foreach ($uninstallerFile in $innoUninstallerFiles) {
            Copy-Item -LiteralPath (Join-Path $Backup $uninstallerFile.Name) -Destination (Join-Path $InstallDir $uninstallerFile.Name) -Force
        }
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    if ($FromInnoSetup -and -not $hadManagedInstall) {
        Remove-Item -LiteralPath $Backup -Recurse -Force
    }
    else {
        Write-Host "Previous installation preserved for rollback at $Backup"
    }
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

        } | Where-Object { -not $_ })
        $unexpectedEntries = @($existingEntries | Where-Object {
            $_.PSIsContainer -or $_.Name -notmatch '^unins\d{3}\.(exe|dat|msg)

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    Write-Host "Previous installation preserved for rollback at $Backup"
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

        })
        if ($unexpectedEntries.Count -gt 0) {
            throw "Refusing to overwrite a non-empty unmanaged directory created at the Inno Setup destination: $InstallDir"
        }
        $innoUninstallerFiles = @($existingEntries | Where-Object { -not $_.PSIsContainer })
    }
    else {
        if ((Get-Content -LiteralPath $oldManifest -Raw | ConvertFrom-Json).product -ne "LUMA") {
            throw "Directory is not owned by LUMA."
        }
        $hadManagedInstall = $true
    }
}

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    Write-Host "Previous installation preserved for rollback at $Backup"
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

            })
        }
    }
}

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        foreach ($uninstallerFile in $innoUninstallerFiles) {
            Copy-Item -LiteralPath (Join-Path $Backup $uninstallerFile.Name) -Destination (Join-Path $InstallDir $uninstallerFile.Name) -Force
        }
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    if ($FromInnoSetup -and -not $hadManagedInstall) {
        Remove-Item -LiteralPath $Backup -Recurse -Force
    }
    else {
        Write-Host "Previous installation preserved for rollback at $Backup"
    }
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

        } | Where-Object { -not $_ })
        $unexpectedEntries = @($existingEntries | Where-Object {
            $_.PSIsContainer -or $_.Name -notmatch '^unins\d{3}\.(exe|dat|msg)

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    Write-Host "Previous installation preserved for rollback at $Backup"
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

        })
        if ($unexpectedEntries.Count -gt 0) {
            throw "Refusing to overwrite a non-empty unmanaged directory created at the Inno Setup destination: $InstallDir"
        }
        $innoUninstallerFiles = @($existingEntries | Where-Object { -not $_.PSIsContainer })
    }
    else {
        if ((Get-Content -LiteralPath $oldManifest -Raw | ConvertFrom-Json).product -ne "LUMA") {
            throw "Directory is not owned by LUMA."
        }
        $hadManagedInstall = $true
    }
}

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    Write-Host "Previous installation preserved for rollback at $Backup"
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

            })
        }
    }
}

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        foreach ($uninstallerFile in $innoUninstallerFiles) {
            Copy-Item -LiteralPath (Join-Path $Backup $uninstallerFile.Name) -Destination (Join-Path $InstallDir $uninstallerFile.Name) -Force
        }
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    if ($FromInnoSetup -and -not $hadManagedInstall) {
        Remove-Item -LiteralPath $Backup -Recurse -Force
    }
    else {
        Write-Host "Previous installation preserved for rollback at $Backup"
    }
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

        } | Where-Object { -not $_ })
        $unexpectedEntries = @($existingEntries | Where-Object {
            $_.PSIsContainer -or $_.Name -notmatch '^unins\d{3}\.(exe|dat|msg)

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    Write-Host "Previous installation preserved for rollback at $Backup"
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"

        })
        if ($unexpectedEntries.Count -gt 0) {
            throw "Refusing to overwrite a non-empty unmanaged directory created at the Inno Setup destination: $InstallDir"
        }
        $innoUninstallerFiles = @($existingEntries | Where-Object { -not $_.PSIsContainer })
    }
    else {
        if ((Get-Content -LiteralPath $oldManifest -Raw | ConvertFrom-Json).product -ne "LUMA") {
            throw "Directory is not owned by LUMA."
        }
        $hadManagedInstall = $true
    }
}

if (-not (Confirm-Install "Install or upgrade LUMA into $InstallDir?")) {
    Write-Host "Cancelled."
    exit 1
}
if (Test-Path -LiteralPath $Stage) {
    throw "Staging directory already exists: $Stage"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $InstallDir) -Force | Out-Null
try {
    New-Item -ItemType Directory -Path $Stage | Out-Null
    Copy-Item -Path (Join-Path $PackageDir "*") -Destination $Stage -Recurse -Force
    Verify-Package $Stage

    & (Join-Path $Stage "luma.exe") setup --check
    if ($LASTEXITCODE -ne 0) {
        throw "Staged LUMA health check failed."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Move-Item -LiteralPath $InstallDir -Destination $Backup
    }
    try {
        Move-Item -LiteralPath $Stage -Destination $InstallDir
        & (Join-Path $InstallDir "luma.exe") version
        if ($LASTEXITCODE -ne 0) {
            throw "Installed LUMA did not start."
        }
    }
    catch {
        if (Test-Path -LiteralPath $InstallDir) {
            Remove-Item -LiteralPath $InstallDir -Recurse -Force
        }
        if (Test-Path -LiteralPath $Backup) {
            Move-Item -LiteralPath $Backup -Destination $InstallDir
        }
        throw
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        Remove-Item -LiteralPath $Stage -Recurse -Force
    }
}

$previousState = $null
$previousStateRoot = if (Test-Path -LiteralPath $Backup) { $Backup } else { $InstallDir }
$previousStatePath = Join-Path $previousStateRoot "share\luma\windows-install-state.json"
if (Test-Path -LiteralPath $previousStatePath) {
    try { $previousState = Get-Content -LiteralPath $previousStatePath -Raw | ConvertFrom-Json } catch { $previousState = $null }
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
$pathAdded = [bool]($previousState -and $previousState.pathAdded)
$already = $parts | Where-Object {
    [IO.Path]::GetFullPath($_).TrimEnd('\') -ieq $InstallDir.TrimEnd('\')
}

if ($AddToPath -or (-not $already -and (Confirm-Action "Add LUMA to your per-user PATH?"))) {
    if (-not $already) {
        [Environment]::SetEnvironmentVariable("Path", (@($parts) + $InstallDir) -join ";", "User")
        $pathAdded = $true
        Write-Host "Added LUMA to per-user PATH. Open a new terminal."
    }
}

$associationOwned = [bool]($previousState -and $previousState.associationOwned)
if ($AssociateLumaFiles -or (Confirm-Action "Associate .luma files with LUMA?")) {
    $classes = "HKCU:\Software\Classes"
    $extension = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
    $existingProgId = if ($extension) { [string]$extension.GetValue("") } else { "" }

    if ($existingProgId -and $existingProgId -ne "LUMA.SourceFile") {
        Write-Warning ".luma is already associated with '$existingProgId'. LUMA left that existing association unchanged."
    }
    else {
        New-Item -Path "$classes\.luma" -Force | Out-Null
        Set-Item -Path "$classes\.luma" -Value "LUMA.SourceFile"
        New-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Force | Out-Null
        Set-Item -Path "$classes\LUMA.SourceFile\shell\open\command" -Value ('"' + (Join-Path $InstallDir "luma.exe") + '" "%1"')
        $associationOwned = $true
    }
    if ($existingProgId -eq "LUMA.SourceFile") { $associationOwned = $true }
}

$stateDir = Join-Path $InstallDir "share\luma"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
@{ schema = 1; pathAdded = $pathAdded; associationOwned = $associationOwned } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stateDir "windows-install-state.json") -Encoding UTF8

$vsix = Get-ChildItem -LiteralPath (Join-Path $InstallDir "share\luma\vscode") -Filter "*.vsix" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($vsix -and (Get-Command code -ErrorAction SilentlyContinue) -and
    ($InstallVSCodeExtension -or (Confirm-Action "Install the bundled LUMA VS Code extension?"))) {
    & code --install-extension $vsix.FullName
}
elseif ($InstallVSCodeExtension) {
    Write-Warning "VS Code CLI or bundled extension was not found; skipped extension installation."
}

if (Test-Path -LiteralPath $Backup) {
    Write-Host "Previous installation preserved for rollback at $Backup"
}
Write-Host "LUMA installed successfully at $InstallDir"
Write-Host "Run: luma version"
