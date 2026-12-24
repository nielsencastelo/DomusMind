$ErrorActionPreference = "Stop"
Push-Location (Join-Path $PSScriptRoot "studio")
try {
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3 setup_studio.py }
    else { python setup_studio.py }
    if ($LASTEXITCODE -ne 0) { throw "Verifique o Python 3." }
    docker compose up -d --build
    if ($LASTEXITCODE -ne 0) { throw "Verifique o Docker Desktop e a porta 8011." }
    for ($i=0; $i -lt 60; $i++) {
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:8787/health" -TimeoutSec 2
            if ($health.ok) {
                Write-Output 'Use ADMIN_TOKEN de studio/.env. Mantenha o arquivo privado.'
                Start-Process "http://localhost:8787"
                return
            }
        } catch { Start-Sleep -Seconds 1 }
    }
    throw "Consulte docker compose logs studio no diretorio studio."
} finally { Pop-Location }
