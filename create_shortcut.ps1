$ws = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$lnkPath = Join-Path $desktop 'Fake Windows Update.lnk'
$currentDir = $PSScriptRoot

$shortcut = $ws.CreateShortcut($lnkPath)
$shortcut.TargetPath = (Join-Path $currentDir 'LaunchSilently.vbs')
$shortcut.WorkingDirectory = $currentDir
$shortcut.Description = 'Fake Windows Update Control Center'
$shortcut.IconLocation = 'shell32.dll,47'
$shortcut.Save()

Write-Host "Desktop shortcut created successfully at: $lnkPath" -ForegroundColor Green
