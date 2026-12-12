param([switch]$Confirmed, [switch]$KeepInstallDirectory)
function Notify-ShellAssociationChanged {
    if (-not ("LumaShellAssociationBroadcast" -as [type])) {
        Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class LumaShellAssociationBroadcast {
    [DllImport("shell32.dll", CharSet = CharSet.Auto)]
    public static extern void SHChangeNotify(uint eventId, uint flags, IntPtr item1, IntPtr item2);
}
"@
    }
    [LumaShellAssociationBroadcast]::SHChangeNotify(0x08000000, 0x0000, [IntPtr]::Zero, [IntPtr]::Zero)
}

function Notify-EnvironmentChanged {
    if (-not ("LumaEnvironmentBroadcast" -as [type])) {
        Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class LumaEnvironmentBroadcast {
    [DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Auto)]
    public static extern IntPtr SendMessageTimeout(
        IntPtr hWnd, uint message, IntPtr wParam, string lParam,
        uint flags, uint timeout, out IntPtr result);
}
"@
    }
    $result = [IntPtr]::Zero
    $sent = [LumaEnvironmentBroadcast]::SendMessageTimeout(
        [IntPtr]0xffff, 0x001A, [IntPtr]::Zero, "Environment",
        0x0002, 5000, [ref]$result)
    if ($sent -eq [IntPtr]::Zero) {
        Write-Warning "Windows did not acknowledge the PATH-change notification. New processes may need a sign-out or restart to see the updated PATH."
    }
}

if (-not $Confirmed) {
    $answer = Read-Host "Type UNINSTALL LUMA to remove this application directory"
    if ($answer -cne "UNINSTALL LUMA") { Write-Host "Uninstall cancelled."; exit 1 }
}
$ErrorActionPreference = "Stop"
$rootItem = Get-Item -LiteralPath $PSScriptRoot -Force
if (($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
    throw "Refusing to uninstall through a symbolic link or junction: $PSScriptRoot"
}
$Root = $rootItem.FullName
$manifestPath = Join-Path $Root "luma-install.json"
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    throw "This directory has no LUMA installation manifest; refusing to schedule deletion."
}
try {
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
}
catch {
    throw "The LUMA installation manifest is unreadable; refusing to schedule deletion."
}
if ($manifest.schema -ne 1 -or $manifest.product -ne "LUMA" -or
    -not (Test-Path -LiteralPath (Join-Path $Root "luma.exe") -PathType Leaf)) {
    throw "This directory is not a recognized LUMA installation; refusing to schedule deletion."
}
$statePath = Join-Path $Root "share\luma\windows-install-state.json"
$state = $null
if (Test-Path -LiteralPath $statePath) {
    try { $state = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json }
    catch { Write-Warning "Installer ownership state is unreadable; leaving PATH and file associations untouched." }
}

if ($state -and $state.pathAdded) {
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $remaining = @($userPath -split ";" | Where-Object {
        if (-not $_) { return $false }
        try { [IO.Path]::GetFullPath($_).TrimEnd('\') -ine $Root.TrimEnd('\') }
        catch { $true }
    })
    [Environment]::SetEnvironmentVariable("Path", ($remaining -join ";"), "User")
    Notify-EnvironmentChanged
}

if ($state -and $state.associationOwned) {
    $classes = "HKCU:\Software\Classes"
    $openCommand = "$classes\LUMA.SourceFile\shell\open\command"
    if (Test-Path -LiteralPath $openCommand) {
        $registered = [string](Get-Item -LiteralPath $openCommand).GetValue("")
        $expected = '"' + (Join-Path $Root "luma.exe") + '" "%1"'
        if ($registered -ceq $expected) {
            $extensionKey = Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
            if ($extensionKey -and $extensionKey.GetValue("") -eq "LUMA.SourceFile") {
                Remove-Item -LiteralPath "$classes\.luma" -Recurse -Force
                Remove-Item -LiteralPath "$classes\LUMA.SourceFile" -Recurse -Force
                Notify-ShellAssociationChanged
            }
        }
    }
}

# Inno Setup invokes this helper before it removes its own uninstaller files.
# LUMA's staged payload is installed by install.ps1 rather than Inno's [Files]
# section, so Inno does not know about those payload files. Always schedule a
# detached cleanup; it waits for Inno to finish, then removes the complete tree.
# The same path is used by direct/ZIP uninstalls because this PowerShell process
# cannot remove its own installation directory.
# Launch a detached cleanup process using an encoded command so paths containing
# spaces, quotes or shell metacharacters cannot alter the cleanup command.
$cleanup = @"
Start-Sleep -Seconds 2
`$target = '$($Root.Replace("'", "''"))'
for (`$attempt = 0; `$attempt -lt 12 -and (Test-Path -LiteralPath `$target); `$attempt++) {
    try {
        Remove-Item -LiteralPath `$target -Recurse -Force -ErrorAction Stop
    }
    catch {
        Start-Sleep -Seconds 1
    }
}
if (Test-Path -LiteralPath `$target) { exit 1 }
"@
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cleanup))
$powerShell = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
Start-Process -FilePath $powerShell -WindowStyle Hidden -ArgumentList "-NoProfile -NonInteractive -EncodedCommand $encoded"
if ($KeepInstallDirectory) { Write-Host "LUMA installer-owned PATH and file association settings have been reverted; final directory cleanup is scheduled after Inno Setup exits." } else { Write-Host "LUMA removal scheduled. Only installer-owned PATH and association changes are reverted. User configuration and project files are preserved." }
