param([string]$Archive, [switch]$Official, [switch]$Analysis)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
if ($Archive) { $Archive = (Resolve-Path -LiteralPath $Archive).Path }
Set-Location $PSScriptRoot
$Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) {
    python -m venv .venv
    if ($LASTEXITCODE) { throw 'Python 3.12 is required.' }
}
$Requirements = @('-r','requirements.txt')
if ($Official) { $Requirements += @('-r','requirements-index.txt') }
if ($Analysis) { $Requirements += @('-r','requirements-analysis.txt') }
& $Python -m pip install @Requirements
if ($LASTEXITCODE) { throw 'Python dependency installation failed.' }
$Clean = Test-Path 'data/job_postings.csv'
$Index = Test-Path 'data/career.sqlite3'
if ($Clean -or $Index) {
    if (-not ($Clean -and $Index)) { throw 'Partial import. See docs/LOCAL_V2.md to complete it before starting.' }
    if ($Archive -or $Official -or $Analysis) { throw 'Cached evidence exists. Start without options, or run app.prepare explicitly to replace it.' }
    Write-Host 'Reusing local tables and index.'
} else {
    $Options = @()
    if ($Archive) { $Options += $Archive }
    elseif (Test-Path 'article.zip') { $Options += 'article.zip' }
    elseif (-not (Test-Path 'final_cleaned_dataset.xls')) { throw 'Use -Archive with the path to article.zip.' }
    if ($Official) { $Options += '--official' }
    if ($Analysis) { $Options += '--analysis' }
    & $Python -m app.prepare @Options
    if ($LASTEXITCODE) { throw 'Evidence import failed.' }
}
$LogDir = Join-Path $PSScriptRoot 'local-logs'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
function Start-LocalService($Port,$Program,$Arguments,$Folder,$Label,$Path) {
    if (-not (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)) {
        $Process = Start-Process -FilePath $Program -ArgumentList $Arguments -WorkingDirectory $Folder -WindowStyle Hidden -PassThru -RedirectStandardOutput "$LogDir\$Label.out.log" -RedirectStandardError "$LogDir\$Label.err.log"
    }
    $Url = "http://127.0.0.1:$Port$Path"
    for ($Attempt=0; $Attempt -lt 40; $Attempt++) {
        if ($Process -and $Process.HasExited) { break }
        try {
            $Response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
            if ($Response.StatusCode -eq 200) { Write-Host "$Label ready at $Url"; return }
        } catch { Start-Sleep -Seconds 1 }
    }
    throw "$Label failed to start. Inspect $LogDir\$Label.err.log"
}
$Frontend = Join-Path $PSScriptRoot 'frontend'
if (-not (Test-Path "$Frontend\node_modules\vite\bin\vite.js")) {
    Push-Location $Frontend
    try {
        npm.cmd ci
        if ($LASTEXITCODE) { throw 'npm ci failed.' }
    } finally { Pop-Location }
}
Start-LocalService 8000 $Python @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000') $PSScriptRoot 'api' '/api/health'
Start-LocalService 5173 (Get-Command node.exe).Source @('node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','5173','--strictPort') $Frontend 'ui' '/'
