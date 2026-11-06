$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root
if (-not (Test-Path -LiteralPath (Join-Path $Root ".env"))) {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    $token = -join ($bytes | ForEach-Object { $_.ToString("x2") })
    [System.IO.File]::WriteAllText((Join-Path $Root ".env"), "RUNNER_TOKEN=$token`nPORT=18765`nADMIN_TOKEN=`n")
}
docker compose --profile build build
if ($LASTEXITCODE -ne 0) { throw "Docker build failed" }
docker compose up -d web runner
if ($LASTEXITCODE -ne 0) { throw "Docker start failed" }
Write-Host "LEANBENCHMARK: http://127.0.0.1:18765"
