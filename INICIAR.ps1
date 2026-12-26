# Uso: INICIAR.bat, com dois cliques, ou .\INICIAR.ps1. Com -Casa, liga tambem o Home Assistant para luzes e tomadas.
# Com -Local, inclui a voz e a escuta que funcionam sem internet: baixa cerca de 850 MB uma vez.
param([switch]$Casa, [switch]$Local)
$ErrorActionPreference = "Stop"
$i = @("en", "pt", "es").IndexOf((Get-Culture).TwoLetterISOLanguageName)
if ($i -lt 0) { $i = 0 }
function Get-Phrase($en, $pt, $es) { return @($en, $pt, $es)[$i] }
function Test-Docker { $ErrorActionPreference = "Continue"; docker info *> $null; return $LASTEXITCODE -eq 0 }

Push-Location (Join-Path $PSScriptRoot "studio")
try {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Start-Process "https://www.docker.com/products/docker-desktop/"
        throw (Get-Phrase "Install Docker Desktop, restart the computer and run this again." "Instale o Docker Desktop, reinicie o computador e execute de novo." "Instala Docker Desktop, reinicia la computadora y ejecuta esto de nuevo.")
    }
    if (-not (Test-Docker)) {
        Write-Output (Get-Phrase "Opening Docker Desktop. This can take two minutes..." "Abrindo o Docker Desktop. Pode levar dois minutos..." "Abriendo Docker Desktop. Puede tardar dos minutos...")
        $app = Join-Path $env:ProgramFiles "Docker\Docker\Docker Desktop.exe"
        if (Test-Path $app) { Start-Process $app }
        for ($n = 0; $n -lt 60 -and -not (Test-Docker); $n++) { Start-Sleep -Seconds 2 }
        if (-not (Test-Docker)) { throw (Get-Phrase "Docker did not start. Open Docker Desktop, wait until it is ready and run this again." "O Docker nao iniciou. Abra o Docker Desktop, espere ficar pronto e execute de novo." "Docker no inicio. Abre Docker Desktop, espera a que este listo y ejecuta esto de nuevo.") }
    }
    # As senhas sao criadas uma unica vez, dentro do Docker: nao precisa de Python instalado.
    if (-not (Test-Path ".env") -or -not (Select-String -Path ".env" -Pattern "^DB_PASSWORD=" -Quiet)) {
        docker run --rm -v "${PWD}:/work" -w /work python:3.11-slim python setup_studio.py | Out-Null
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path ".env")) { throw (Get-Phrase "Could not create studio/.env." "Nao consegui criar studio/.env." "No pude crear studio/.env.") }
    }
    Write-Output (Get-Phrase "Starting Domus. The first time takes a few minutes..." "Ligando o Domus. Na primeira vez, leva alguns minutos..." "Iniciando Domus. La primera vez tarda unos minutos...")
    if ($Local -and -not (Select-String -Path ".env" -Pattern "^DM_LOCAL_VOICE=" -Quiet)) { [IO.File]::AppendAllText((Join-Path $PWD ".env"), "`nDM_LOCAL_VOICE=1`n") }
    # Com RELAY_URL preenchido em .env, liga também o agente da Alexa.
    $files = @("-f", "compose.yaml")
    if (Select-String -Path ".env" -Pattern "^RELAY_URL=\S+" -Quiet) { $files += @("-f", "compose.kinghost.yaml") }
    docker compose @files up -d --build
    if ($LASTEXITCODE -ne 0) { throw (Get-Phrase "Check Docker Desktop and ports 8787 and 8011." "Verifique o Docker Desktop e as portas 8787 e 8011." "Revisa Docker Desktop y los puertos 8787 y 8011.") }
    if ($Casa) {
        docker compose -f casa/compose.yaml up -d --build
        if ($LASTEXITCODE -ne 0) { throw (Get-Phrase "Home Assistant did not start. Check port 8123." "O Home Assistant nao iniciou. Verifique a porta 8123." "Home Assistant no inicio. Revisa el puerto 8123.") }
    }
    for ($n = 0; $n -lt 60; $n++) {
        try {
            if ((Invoke-RestMethod -Uri "http://127.0.0.1:8787/health" -TimeoutSec 2).ok) {
                # O token vai depois do #: fica no navegador e o painel o retira do endereco.
                $token = (Select-String -Path ".env" -Pattern "^ADMIN_TOKEN=(\S+)").Matches[0].Groups[1].Value
                Start-Process "http://localhost:8787/#token=$token"
                if ($Casa) { Start-Process "http://localhost:8123" }
                Write-Output (Get-Phrase "Ready: http://localhost:8787" "Pronto: http://localhost:8787" "Listo: http://localhost:8787")
                return
            }
        } catch { Start-Sleep -Seconds 1 }
    }
    throw (Get-Phrase "Domus did not answer. In the studio folder, run: docker compose logs studio" "O Domus nao respondeu. Na pasta studio, execute: docker compose logs studio" "Domus no respondio. En la carpeta studio, ejecuta: docker compose logs studio")
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Yellow
    exit 1
} finally { Pop-Location }
