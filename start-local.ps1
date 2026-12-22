$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if (-not (Test-Path '.venv\Scripts\python.exe')) {
    python -m venv .venv
}
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
& $Python -m pip install -r requirements.txt
& $Python -m app.prepare
if ($LASTEXITCODE -ne 0) { throw "Check supplied source files and the setup guide." }
Push-Location frontend
npm install
Pop-Location

$LogDir = Join-Path $ProjectRoot 'local-logs'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
if (-not (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)) {
    Start-Process -FilePath $Python -ArgumentList @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000') -WorkingDirectory $ProjectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir 'api.out.log') -RedirectStandardError (Join-Path $LogDir 'api.err.log')
}
if (-not (Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue)) {
    $Npm = (Get-Command npm.cmd).Source
    Start-Process -FilePath $Npm -ArgumentList @('run','dev','--','--host','127.0.0.1','--port','5173') -WorkingDirectory (Join-Path $ProjectRoot 'frontend') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir 'ui.out.log') -RedirectStandardError (Join-Path $LogDir 'ui.err.log')
}
Write-Host 'AI Skill Demand Supply is starting:'
Write-Host '  UI:  http://localhost:5173'
Write-Host '  API: http://localhost:8000'
Write-Host 'Logs: local-logs\'
