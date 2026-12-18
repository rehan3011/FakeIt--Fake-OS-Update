$ws = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$lnkPath = Join-Path $desktop 'FakeIt.lnk'
$currentDir = $PSScriptRoot

$shortcut = $ws.CreateShortcut($lnkPath)
$shortcut.TargetPath = (Join-Path $currentDir 'LaunchSilently.vbs')
$shortcut.WorkingDirectory = $currentDir
$shortcut.Description = 'FakeIt Control Center'
$iconPath = Join-Path $currentDir 'assets\icon.ico'
if (Test-Path $iconPath) {
    $shortcut.IconLocation = $iconPath
} else {
    $shortcut.IconLocation = 'shell32.dll,47'
}
$shortcut.Save()

Write-Host "Desktop shortcut created successfully at: $lnkPath" -ForegroundColor Green
