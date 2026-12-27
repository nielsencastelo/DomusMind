# Roda o Studio direto no WSL, sem Docker, usando o Ollama do Windows. Uso: .\RODAR-WSL.ps1   Para desligar: .\RODAR-WSL.ps1 -Parar
# Com -Local, instala uma vez a voz e a escuta que funcionam sem internet (cerca de 850 MB).
param([switch]$Parar, [switch]$Local)
$ErrorActionPreference = "Stop"
$pasta = Join-Path $env:LOCALAPPDATA "DomusMind"
$registro = Join-Path $pasta "wsl.pid"
New-Item -ItemType Directory -Force $pasta | Out-Null

function Stop-Domus {
    if (-not (Test-Path $registro)) { return }
    foreach ($linha in Get-Content $registro) {
        $id, $inicio = $linha -split ";"
        $p = Get-Process -Id $id -ErrorAction SilentlyContinue
        # O Windows reaproveita numeros de processo: confere o horario antes de encerrar.
        if ($p -and $p.StartTime.Ticks -eq [long]$inicio) { Stop-Process -InputObject $p -Force }
    }
    wsl.exe -e bash -c 'f=~/.local/share/domusmind/studio.pid; [ -f $f ] && kill $(cat $f) 2>/dev/null; rm -f $f; true'
    Remove-Item $registro
}
function Save-Id($p) { "$($p.Id);$($p.StartTime.Ticks)" | Add-Content $registro }

Stop-Domus
if ($Parar) { Write-Output "Domus desligado."; return }
# O Windows demora um pouco a soltar a porta de quem acabou de fechar.
for ($n = 0; $n -lt 20 -and (Get-NetTCPConnection -State Listen -LocalPort 8787 -ErrorAction SilentlyContinue); $n++) { Start-Sleep -Milliseconds 500 }
if (Get-NetTCPConnection -State Listen -LocalPort 8787 -ErrorAction SilentlyContinue) { throw "A porta 8787 esta em uso. Feche o Studio do Docker antes." }
if (-not (Test-Path (Join-Path $PSScriptRoot "studio\.env"))) { throw "Falta studio\.env. No WSL, rode: python3 studio/setup_studio.py" }

$ip = (wsl.exe -e sh -c "ip route show default | cut -d' ' -f3" | Select-Object -First 1).Trim()
$python = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
if (-not $python) { throw "Instale o Python no Windows: ele leva o WSL ate o Ollama." }
# Chave nova a cada vez, so entre o Studio e o ajudante do Windows.
$bytes = New-Object byte[] 24
[Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$env:DM_HELPER = [BitConverter]::ToString($bytes) -replace "-"
$env:WSLENV = (@($env:WSLENV, "DM_HELPER", "DM_LOCAL_VOICE") | Where-Object { $_ }) -join ":"
$env:DM_LOCAL_VOICE = if ($Local) { "1" } else { "" }
$ponte = Start-Process $python -ArgumentList "`"$PSScriptRoot\scripts\ponte_wsl.py`" $ip 11434 8123 8000" -WindowStyle Hidden -PassThru -RedirectStandardError "$pasta\ponte.log"
Save-Id $ponte

$raiz = (wsl.exe -e wslpath -a ($PSScriptRoot -replace "\\", "/")).Trim()
$studio = Start-Process wsl.exe -ArgumentList "-e bash `"$raiz/scripts/studio_wsl.sh`"" -WindowStyle Hidden -PassThru -RedirectStandardOutput "$pasta\studio.log" -RedirectStandardError "$pasta\studio-erros.log"
Save-Id $studio

Write-Output "Ligando o Domus no WSL. Na primeira vez, baixa o banco e pode levar alguns minutos..."
for ($n = 0; $n -lt $(if ($Local) { 2400 } else { 1200 }); $n++) {
    Start-Sleep -Milliseconds 500
    if ($studio.HasExited) { Get-Content "$pasta\studio.log", "$pasta\studio-erros.log" -Tail 10; throw "O Studio nao iniciou." }
    try { if ((Invoke-RestMethod "http://127.0.0.1:8787/health" -TimeoutSec 2).ok) {
        $token = (Select-String -Path "$PSScriptRoot\studio\.env" -Pattern "^ADMIN_TOKEN=(\S+)").Matches[0].Groups[1].Value
        Start-Process "http://127.0.0.1:8787/#token=$token"
        Write-Output "Pronto: http://127.0.0.1:8787  (desligar: .\RODAR-WSL.ps1 -Parar)"
        return
    } } catch { }
}
throw "O Studio nao respondeu. Veja $pasta\studio-erros.log"
