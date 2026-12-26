# Esqueceu a senha do Home Assistant deste computador? Troca so a senha: aparelhos e configuracoes ficam. Uso: .\NOVA-SENHA-CASA.ps1
param([string]$Usuario, [Security.SecureString]$Senha, [string]$Conteiner = "domus-casa-homeassistant-1")
$ErrorActionPreference = "Stop"
$auth = "python -m homeassistant --script auth --config /config"
$existe = docker ps --filter "name=^$Conteiner$" --format "{{.Names}}"
if (-not $existe) { throw "O Home Assistant nao esta ligado. No painel, em Automacao, clique em Ligar para mim." }

$contas = @(docker exec $Conteiner sh -c "$auth list" | Where-Object { $_ -match "^[A-Za-z0-9_.@-]+$" })
if (-not $contas) { throw "Este Home Assistant ainda nao tem conta. Crie pelo painel, em Automacao." }
if (-not $Usuario) {
    if ($contas.Count -eq 1) { $Usuario = $contas[0] } else {
        Write-Host "Contas: $($contas -join ', ')"
        $Usuario = Read-Host "Qual delas"
    }
}
if ($contas -notcontains $Usuario) { throw "Conta nao encontrada: $Usuario" }

function Read-Text($s) { [Net.NetworkCredential]::new("", $s).Password }
if (-not $Senha) {
    Write-Host "Usuario: $Usuario"
    $Senha = Read-Host "Senha nova, 8 caracteres ou mais (nao aparece ao digitar)" -AsSecureString
    if ((Read-Text $Senha) -cne (Read-Text (Read-Host "Repita a senha nova" -AsSecureString))) { throw "As senhas sao diferentes. Nada mudou." }
}
$texto = Read-Text $Senha
if ($texto.Length -lt 8) { throw "Use 8 caracteres ou mais. Nada mudou." }

# A senha vai pela entrada do comando, em base64: nao fica no historico nem na lista de programas do Windows.
$troca = 'read -r B; P=$(printf %s "$B" | tr -d "\r" | base64 -d); ' + $auth + ' change_password $1 "$P"'
$resposta = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($texto)) | docker exec -i $Conteiner sh -c ($troca -replace '"', '\"') sh $Usuario
if ($LASTEXITCODE -ne 0 -or "$resposta" -notmatch "changed") { throw "Nao consegui trocar a senha. $resposta" }
Write-Host "Senha trocada. Reiniciando o Home Assistant..."
docker restart $Conteiner | Out-Null
Write-Host "Pronto. Espere um minuto e, em Automacao, clique em Entrar no Home Assistant. Usuario: $Usuario"
