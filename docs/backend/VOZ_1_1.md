# Backend de voz 1.1 — F3

## Contrato do Studio

`POST /api/v1/chat/query` recebe os mesmos campos de `/api/v1/chat` e devolve
`session_id`, `intent`, `response`, `provider_used` e `history`. Exemplo sintético

```json
{"message":"Quanto é sete vezes oito?","session_id":"teste-01"}
```

O servidor escolhe o grafo pela rota. O grafo de consulta exclui os nós de câmera
e automação. Para essas intenções responde com uma recusa fixa, sem gerar outra
resposta pelo modelo. Assim o Studio pode aplicar a própria autorização de câmera.
Se um backend antigo retornar 404, mantenha a falha. Usar o chat completo como
alternativa permitiria acionar dispositivos.

A consulta mantém histórico, memória, busca e provedores configurados no backend.
Esses recursos podem acessar serviços externos. Mantenha a restrição do Studio
ao backend no modo local estrito. O chat completo e o WebSocket preservam as
funções anteriores. Restrinja o acesso a essas interfaces:
veja [acesso/](../acesso/README.md).

## Seleção da câmera

- `POST /api/v1/vision/describe` aceita o campo `room`. Omitir o campo ou enviar
  `null` seleciona a padrão. No vídeo, use `GET /api/v1/vision/stream/default`.
- Um nome em `room` ou em `/api/v1/vision/stream/{room}` procura câmera, nome
  interno ou nome de exibição do cômodo. Um cômodo precisa ter uma única câmera
  ou uma única padrão. Nomes vazios, inexistentes ou ambíguos retornam 404.
  Falha no cadastro ao consultar um nome retorna 503.
- No chat completo, o nome extraído precisa aparecer na mensagem como termo
  inteiro. A extração ainda depende do modelo. A verificação de localização
  quando ele omite o nome cobre frases comuns em português e pode falhar
  com outras construções. Para selecionar uma câmera de forma determinística,
  use o campo estruturado da API de visão.

## Reproduzir em PowerShell a partir da raiz

```powershell
$venv = Join-Path $env:TEMP ("domus-f3-" + [guid]::NewGuid())
python -m venv $venv
$python = Join-Path $venv 'Scripts\python.exe'
& $python -m pip install -r backend/tests/requirements.txt
& $python -m pip check
Push-Location backend
try {
    & $python -B -m unittest discover -s tests -v
} finally {
    Pop-Location
}
```

Em 24/12/2026, os nove testes passaram no Windows com Python 3.11.18 e
3.14.6, em ambientes separados. O comando `pip check` passou em ambos.
O comando de luz gerou zero chamadas simuladas no modo de consulta e uma
no chat completo.

FastAPI e LangGraph rodam no processo de teste. SQLite em memória recebe
apenas cômodos e câmeras fictícios. Captura, inferência, memória e acionamento
de luz são simulados. O teste cobre parte de T08 e o isolamento de automação.
Não valida o Studio de ponta a ponta, o PostgreSQL, o HA real, o áudio ou aparelhos.
