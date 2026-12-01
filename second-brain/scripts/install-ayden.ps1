# Adds an `ayden` command to PowerShell (Windows).
#   ayden        -> start Second Brain if needed and open the dashboard
#   ayden stop   -> stop it
# Run from PowerShell:  powershell -ExecutionPolicy Bypass -File scripts\install-ayden.ps1
# Safe to run again: it replaces its own block instead of adding a second one.

$Dir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Py = Join-Path $Dir '.venv\Scripts\python.exe'
if (-not (Test-Path $Py)) {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if (-not $cmd) { Write-Error 'Python not found. Install it, then follow the README setup first.'; exit 1 }
    $Py = $cmd.Source
}

$Start = '# >>> second-brain ayden >>>'
$End = '# <<< second-brain ayden <<<'
$Block = @"
$Start
function ayden {
    Push-Location '$Dir'
    try {
        if (`$args.Count) { & '$Py' -m secondbrain @args } else { & '$Py' -m secondbrain open }
    } finally { Pop-Location }
}
$End
"@

if (-not (Test-Path $PROFILE)) { New-Item -ItemType File -Force -Path $PROFILE | Out-Null }
$Content = Get-Content -Raw -Path $PROFILE
if ($null -eq $Content) { $Content = '' }
$Pattern = '(?s)' + [regex]::Escape($Start) + '.*?' + [regex]::Escape($End) + '\r?\n?'
$Content = [regex]::Replace($Content, $Pattern, '')
Set-Content -Path $PROFILE -Value ($Content.TrimEnd() + "`r`n" + $Block + "`r`n")

Write-Host "Added the 'ayden' command to $PROFILE"
Write-Host 'Open a new PowerShell window, then type: ayden'
Write-Host "If PowerShell says scripts are disabled, run once: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned"
