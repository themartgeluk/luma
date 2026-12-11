param([switch]$Confirmed)
if (-not $Confirmed) {
    $answer = Read-Host "Type UNINSTALL LUMA to remove this application directory"
    if ($answer -cne "UNINSTALL LUMA") { Write-Host "Uninstall cancelled."; exit 1 }
}
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path $PSScriptRoot).Path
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
            }
        }
    }
}

$escaped = $Root.Replace("'", "''")
$command = "Start-Sleep -Seconds 3; Remove-Item -LiteralPath '$escaped' -Recurse -Force -ErrorAction SilentlyContinue"
Start-Process -FilePath "powershell.exe" -WindowStyle Hidden -ArgumentList @("-NoProfile", "-Command", $command)
Write-Host "LUMA removal scheduled. Only installer-owned PATH and association changes are reverted. User configuration and project files are preserved."
