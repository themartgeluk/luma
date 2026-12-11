param([switch]$Confirmed)
if(-not $Confirmed){
 $answer=Read-Host "Type UNINSTALL LUMA to remove this application directory"
 if($answer -cne "UNINSTALL LUMA"){Write-Host "Uninstall cancelled.";exit 1}
}
$ErrorActionPreference="Stop"
$Root=(Resolve-Path $PSScriptRoot).Path
$userPath=[Environment]::GetEnvironmentVariable("Path","User")
$remaining=@($userPath -split ";"|Where-Object{$_ -and ([IO.Path]::GetFullPath($_).TrimEnd("\") -ine $Root.TrimEnd("\"))})
[Environment]::SetEnvironmentVariable("Path",($remaining -join ";"),"User")
$classes="HKCU:\Software\Classes";$openCommand="$classes\LUMA.SourceFile\shell\open\command"
if(Test-Path -LiteralPath $openCommand){
 $registered=(Get-Item -LiteralPath $openCommand).GetValue("")
 if($registered -and $registered.IndexOf($Root,[StringComparison]::OrdinalIgnoreCase) -ge 0){
  $extensionKey=Get-Item -LiteralPath "$classes\.luma" -ErrorAction SilentlyContinue
  if($extensionKey -and $extensionKey.GetValue("") -eq "LUMA.SourceFile"){
   Remove-Item -LiteralPath "$classes\.luma" -Recurse -Force -ErrorAction SilentlyContinue
   Remove-Item -LiteralPath "$classes\LUMA.SourceFile" -Recurse -Force -ErrorAction SilentlyContinue
  }
 }
}
$escaped=$Root.Replace("'","''")
$command="Start-Sleep -Seconds 3; Remove-Item -LiteralPath '$escaped' -Recurse -Force -ErrorAction SilentlyContinue"
Start-Process -FilePath "powershell.exe" -WindowStyle Hidden -ArgumentList @("-NoProfile","-Command",$command)
Write-Host "LUMA removal scheduled. User configuration and project files are preserved."
