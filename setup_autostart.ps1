$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$python = Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe"
$taskName = "Friday Assistant"
$userId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

if (-not (Test-Path $python)) {
    throw "Python 3.13 was not found at $python. Update this script with the Python executable used to run Friday."
}

$action = New-ScheduledTaskAction `
    -Execute $python `
    -Argument "-u `"$projectRoot\run.py`"" `
    -WorkingDirectory $projectRoot
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $userId
$principal = New-ScheduledTaskPrincipal `
    -UserId $userId `
    -LogonType Interactive `
    -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet `
    -MultipleInstances IgnoreNew `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description "Start the Friday assistant when this user signs in." `
    -Force | Out-Null

Write-Output "Friday will start when $userId signs in."