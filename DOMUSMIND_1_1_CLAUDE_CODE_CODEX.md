# DomusMind 1.1 — integração de voz, visão e automação residencial

**Plano de implementação e prompts para Claude Code e Codex**  
Nielsen Castelo · 24 de dezembro de 2026 · Base local DomusMind Studio 1.0

## 1. Como usar este arquivo

1. Salve este Markdown na pasta já descompactada que contém `studio/`, `backend/`, `frontend/` e `iniciar.sh`. Abra essa pasta no VS Code pelo WSL2.
2. Cole o **Prompt A** no Claude Code. Deixe-o implementar e testar a primeira versão. Mantenha o terminal aberto até receber o relatório e ver as alterações em disco.
3. Depois abra o Codex **na mesma pasta e na mesma branch** e cole o **Prompt B**. Ele revisará o código, corrigirá problemas e empacotará a entrega. Evite dois agentes escrevendo simultaneamente na mesma árvore.
4. Use o **Prompt C** no Precision para o teste físico assistido. Se preferir um único agente, use A, B e C em sequência. Os nomes dos agentes podem ser trocados.

**Resultado esperado.** Conversar com o DomusMind por um terminal Home Assistant Assist com perguntas livres em português. Manter o Echo principal e seus Sonoff operando com a Alexa original. Consultar uma câmera autorizada, ouvir a resposta no terminal de origem e escolher IA local ou Gemini. O Echo Dot Assist entra como terminal compatível de laboratório. O desempenho ainda precisa ser medido.

### Prompt A — Claude Code · implementar

```text
Leia integralmente DOMUSMIND_1_1_CLAUDE_CODE_CODEX.md na raiz e as instruções aplicáveis ao workspace. Trabalhe no DomusMind já descompactado. Execute as fases F0 a F6 deste documento. Quero alterações reais, código completo, arquivos de configuração, testes e documentação. Não encerre a tarefa ao apresentar o plano.

Comece conferindo as versões, a estrutura e o estado do repositório. Preserve alterações locais, configurações, chaves e dados. Se for uma pasta sem .git, trabalhe nela com cópia de segurança dos arquivos alterados e inventário de mudanças. Não substitua a pasta pelo GitHub. Não publique nada. Leia o repositório Gamer92000/echo-dot-assist com a revisão e os critérios da seção 4. Implemente a integração funcional por Home Assistant, com componente ConversationEntity e testes de compatibilidade rastreáveis ao projeto original. Mantenha a skill, as rotas v1, os scripts e o uso autônomo do Studio.

Prioridade máxima: um fluxo vertical funcionando. Uma pergunta chega pelo Assist, o Studio valida o terminal e escolhe a câmera correta ou o chat, consulta o provedor permitido e a resposta volta ao Assist. Preserve o controle nativo dos Sonoff. Não modifique firmware, não opere a casa e não envie imagens reais ao exterior durante o desenvolvimento. Se faltar um aparelho ou credencial, use uma simulação na fronteira da dependência e prossiga nas outras fases. Não registre uma simulação como validação física.

Execute a suíte antes e depois. Documente arquivos modificados, resultados, limitações e comandos reproduzíveis em docs/voice-1.1/HANDOFF.md. Inclua um inventário de reúso e a revisão realmente lida. Entregue a árvore implementada para revisão pelo Codex. Não faça push, publicação, ativação de serviços externos ou alteração de equipamentos.
```

### Prompt B — Codex · revisar, corrigir e entregar

```text
Leia DOMUSMIND_1_1_CLAUDE_CODE_CODEX.md e docs/voice-1.1/HANDOFF.md na mesma pasta em que o Claude Code trabalhou. Se o relatório faltar, inspecione a árvore e reconstrua o inventário. Revise o diff e os arquivos novos, inclusive os não rastreados. Faça uma revisão independente e corrija os problemas encontrados. Não fique apenas no parecer. Complete as fases pendentes que forem executáveis por software.

Compare cada recurso prometido com uma implementação chamada de verdade. Verifique se o Home Assistant carrega a integração, se o agente recebe conversation_id e origem confiável, se o teste ponta a ponta alcança o Studio, se o áudio volta ao terminal correto e se os modelos aceitam o formato multimodal escolhido. Confira os contratos na versão do HA efetivamente instalada. Revise a compatibilidade real com Gamer92000/echo-dot-assist, o inventário de licenças e a diferença entre código incorporado e interoperabilidade. Execute a matriz T01–T16. Corrija regressões e acrescente testes. Inspecione o painel no navegador com câmera simulada, desktop e celular.

Preserve o Echo principal, a conta Amazon, os vínculos dos Sonoff, os segredos e volumes. Não envie dados privados a provedores externos nem faça ações físicas. Separe resultados simulados, integração local e testes físicos pendentes. Verifique inicialização limpa e atualização da versão 1.0 com dados sintéticos. Gere os artefatos da seção 9, extraia o ZIP em diretório temporário, repita testes e confira a ausência de segredos. Entregue comandos exatos para o Precision 5860 e uma lista curta de pendências comprovadas. Não faça push nem publique.
```

### Prompt C — teste assistido no Precision

```text
Estou no Precision 5860. Leia o guia 1.1 gerado e os relatórios. Confirme a raiz, o Docker Desktop, WSL2, versões, portas, GPU e conectividade local sem imprimir segredos. Use o procedimento de atualização reversível documentado. Suba somente os serviços de teste necessários, sem substituir ou interromper uma instância já ativa. Confira health, logs redigidos e painel. Não altere grupos, rotinas, firmware ou dispositivos físicos.

Faça primeiro o teste de texto e imagem sintética com Ollama local. Depois me oriente no painel, uma etapa por vez, para escolher a EMEET e validar a Hikvision. Eu digitarei localmente as credenciais. Não peça a senha no chat. Antes de uma captura real, envio externo, comando físico ou mudança de conta, explique o efeito e aguarde minha decisão específica. Valide o Assist por texto, depois por voz, e por último a skill no Echo original. Não suponha que tenho um Echo já convertido. Registre tempos, erros, custo quando disponível e resultado de cada etapa em docs/voice-1.1/TESTE_PRECISION.md sem armazenar imagens, áudio ou dados pessoais. Se houver erro, identifique a camada, corrija o software e repita o teste correspondente.
```

## 2. Ponto de partida conferido

| Item | Base conhecida |
|---|---|
| Máquina | Dell Precision 5860, 64 GB de RAM, RTX A2000 com 12 GB, Windows 11, WSL2, Docker Desktop e Ollama |
| Arquivo completo | DomusMind.zip, 120 arquivos. SHA-256 do ZIP original `de68ee971b3517dcc4c4d5fea6cdaccafeae84710878158094123c8e1851742b`. A árvore extraída pode ter alterações posteriores. |
| DomusMind | [Código de origem](https://github.com/nielsencastelo/DomusMind/tree/5a41bbc36d0b1f179afce23fc12ea558ec5d2033) mais Studio local. O clone público sozinho pode perder o módulo extra. |
| Echo | Provável Echo Dot 4, B7W64E, codinome brownie. Aplicativo mostrou 13759592580. Confirmar modelo físico. Firmware isolado não confirma geração nem suporte de voz. |
| Câmeras | Hikvision IP dome, modelo e IP a confirmar. Webcam EMEET via navegador. Não presumir o IP de exemplo do projeto nem que a câmera vê a entrada. |
| Automação | Sonoff já controlado pela Alexa. Levantar modelo, integração e entidade antes de propor migração. Nenhum novo pareamento é necessário para manter o controle atual. |

**Arquivos para ler antes de editar**

- `studio/server.py` reúne configuração cifrada, captura RTSP, Gemini, Ollama, memória, painel e ponte. Porta 8787 para administração. Porta 8011 para POST /voice. A versão atual recebe texto e devolve texto.
- `studio/web/{index.html,ui.js,style.css}`, `studio/setup_studio.py`, `studio/compose.yaml`, `studio/test_studio.py`, `studio/test_voice_local.py`, `studio/VOZ.md`, `LEIA_PRIMEIRO.md`.
- `studio/integrations/{lambda_function.py,pt-BR.json,ha-rest.yaml,ha-automation.yaml}`. O YAML usa frases fixas e um identificador constante. A Lambda deriva o identificador do aparelho e verifica a lista permitida. Isso ainda não cria um agente geral do Assist.
- `backend/app/api/v1/{chat,vision,devices}.py`, `backend/app/agents/orchestrator.py`, `backend/app/services/{vision_service,llm_router,ha_service}.py`, `backend/app/repositories/room_repo.py`. Revisar como ações, fontes padrão e provedores alternativos são escolhidos.
- `frontend/src/components/app-shell.tsx` contém o atalho desktop. O Studio deve continuar acessível sem Next.js.

**Limitações a corrigir.** Hoje o contexto depende do terminal, provedor e modelo. Os resultados usam a última tarefa por aparelho. O Studio tem uma única câmera RTSP. A rota de chat original pode operar dispositivos ou escolher outros provedores. Não encaminhar entradas de voz sem política ao chat irrestrito. A configuração de nuvem do Studio não controla automaticamente o backend principal.

## 3. Arquitetura de referência

```mermaid
flowchart TD
    A["Echo original"] --> B["Alexa"]
    B --> C["Sonoff e rotinas atuais"]
    B --> D["Skill Central Domus"]
    D --> E["Lambda e túnel autenticado"]
    E --> F["Ponte de voz do Studio"]
    G["Echo Dot Assist ou outro satélite"] --> H["Home Assistant Assist"]
    H --> I["Agente DomusMind"]
    I --> F
    F --> J["Políticas e roteamento"]
    J --> K["Visão da câmera autorizada"]
    J --> L["Conversa e memória"]
    J --> M["Entidades permitidas do HA"]
    K --> N["Ollama ou Gemini"]
    L --> N
```

O diagrama mostra o caminho de ida. A resposta volta pelo canal de origem. No Assist, o HA gerencia transcrição e síntese. A skill recebe pedidos interpretados pela Amazon e responde com PlainText. Não duplique STT/TTS nem trate /voice como receptor de áudio. O terminal convertido não conserva automaticamente as funções originais da Amazon.

**Dois modos independentes.** O Echo original exige a invocação da skill. Um satélite com DomusMind selecionado como agente do Assist permite perguntas livres após a ativação. Ter as duas opções no painel não alterna firmware. O modo inteiramente local exige STT, TTS, modelo, memória e integrações locais verificados, sem Alexa original no trajeto.

## 4. Incorporar o projeto Gamer92000 com rastreabilidade

Fonte correta — [Gamer92000/echo-dot-assist](https://github.com/Gamer92000/echo-dot-assist). Revisão de referência consultada — [b4016c4371298fbbaeee1867ddc8322161757c41](https://github.com/Gamer92000/echo-dot-assist/tree/b4016c4371298fbbaeee1867ddc8322161757c41). O serviço em C, hassmic, roda no terminal. O Home Assistant é o ponto de integração recomendado. ESPHome é a primeira opção. Wyoming é uma alternativa com conjunto diferente de recursos.

**Leitura isolada no WSL**. Essa etapa lê fontes públicas, sem executar instaladores externos. Se Git não estiver disponível, obtenha os arquivos oficiais da revisão por HTTPS, registre a procedência e confira os hashes. Mantenha a validação TLS.

```bash
REF=b4016c4371298fbbaeee1867ddc8322161757c41
UPSTREAM=$(mktemp -d)
GIT_LFS_SKIP_SMUDGE=1 git clone --no-checkout --filter=blob:none \
  https://github.com/Gamer92000/echo-dot-assist.git "$UPSTREAM"
git -C "$UPSTREAM" rev-parse --verify "$REF^{commit}"
git -C "$UPSTREAM" show "$REF:LICENSE"
git -C "$UPSTREAM" show "$REF:NOTICE" | head -n 60
git -C "$UPSTREAM" ls-tree -r --name-only "$REF" -- src/hassmic tests
```

Se a referência não estiver disponível, registre a divergência, identifique a revisão pública que conseguiu verificar e refaça a comparação. Não invente um SHA ou uma versão compatível.

| Material original | Trabalho esperado na versão 1.1 |
|---|---|
| README, DEVELOPMENT.md e [wiki do HA](https://github.com/Gamer92000/echo-dot-assist/wiki/In-Home-Assistant) | Registrar capacidades reais, versão do HA e requisitos do terminal. A referência recomenda HA 2026.8 ou posterior. Validar a versão instalada. |
| src/hassmic/proto_esphome.c e src/hassmic/esphome_api.h | Mapear as capacidades disponibilizadas ao HA. Consumir o registro do HA. Não duplicar a pilha ESPHome em Python. |
| src/hassmic/proto_wyoming.c, wyoming.c e wyoming.h | Comparar eventos, cancelamento, encerramento e recursos indisponíveis. Identificar quando é viável usar o modo alternativo. |
| tests/esphome_common.py, tests/fake_ha_esphome.py, tests/fake_ha_remote_followup.py e tests/fake_ha_remote_retry.py | Examinar os cenários. Adaptar pelo menos um caso útil de código de teste ou fixture sob licença compatível, com proveniência, e exercitar uma sequência realista de turnos ou falha. Esses testes emulam HA e não provam que um Echo físico funciona. |
| devices/brownie/README.md | Conferir apenas a matriz de compatibilidade. Na revisão consultada o projeto relata conexão de uma unidade com o HA, com voz ainda sem validação completa nessa configuração. |

Gerar `integrations/echo_dot_assist/upstream.lock.json` com URL, commit, data, arquivos consumidos, SHA-256, licença e destino. Criar `docs/voice-1.1/REUSO.md` classificando cada item como incorporado, adaptado, interoperável ou apenas estudado. Guardar os arquivos de teste reutilizados em `tests/compat/echo_dot_assist/`. Se nenhum trecho for adequado, documentar por que e implementar testes de contrato próprios. Não reivindicar incorporação direta nesse caso.

Preservar copyright, [LICENSE](https://github.com/Gamer92000/echo-dot-assist/blob/main/LICENSE) e [NOTICE](https://github.com/Gamer92000/echo-dot-assist/blob/main/NOTICE) aplicáveis. Revisar licenças por arquivo, inclusive dependências de terceiros. Evitar importar a árvore inteira, segredos, binários, imagens de sistema ou atualizadores. Não automatizar alterações de firmware. Se houver satélite já operacional, testá-lo pela interface documentada do HA.

## 5. Fases executáveis

### F0 · Inventário e base de comparação

- Detectar a raiz verdadeira. Um ZIP extraído pode ter dois diretórios DomusMind aninhados. Usar Git somente se a pasta pertence ao projeto certo. Não criar commits automaticamente.
- Verificar versões do Python, Docker Compose, GPU, Ollama, HA e portas 8787, 8011, 8000, 8123 e 11434. Não despejar variáveis de ambiente ou o Compose resolvido no relatório.
- Repetir os 11 testes originais em ambiente isolado. Levantar tempo de resposta, vazamento de contexto entre terminais e comportamento de câmera ausente com dados sintéticos. Criar `BASELINE.md`.

```bash
test -f studio/server.py && test -f backend/app/agents/orchestrator.py
python3 --version
docker compose version
python3 -m venv /tmp/domus-test-11
/tmp/domus-test-11/bin/python -m pip install -r studio/requirements.txt
/tmp/domus-test-11/bin/python -B studio/test_studio.py
```

Use Python 3.11 ou 3.12. O componente HA pode exigir outro Python. Teste-o separadamente na versão suportada. Se um ambiente já existir, crie outro temporário.

### F1 · Contratos, configuração e proteção

- Manter `studio/server.py` como ponto de entrada. Separar módulos pequenos de configuração, terminais, provedores, câmera e tarefas somente onde houver ganho. Atualizar Dockerfile e .dockerignore para incluir os módulos novos. Preservar importações e contratos usados pelos testes existentes.
- Manter a leitura de settings.bin e STORAGE_KEY. Versionar o esquema e testar migração atômica com backup cifrado. Preservar credenciais e permissões. Um campo secreto em branco continua mantendo o valor salvo. Não regenerar a chave ao atualizar.
- Criar cadastro de terminais com nome, cômodo, tipo, origem, identificador confiável, permissões, câmera autorizada, última atividade e capacidades observadas. Permitir revogação imediata. Separar indisponível, não configurado, simulado e conectado.
- Autenticar o adaptador e vincular os IDs a uma lista explícita. Hash do cliente sozinho não prova identidade. Recusar por padrão câmera e ações sem origem confiável. Nunca transformar a fala em URL, nome arbitrário de serviço ou código executável.
- Preservar POST /voice v1 com action ask, camera ou result, identificador hexadecimal de 64 posições e resposta speech. Criar interface v2 independente ou extensão compatível para request_id, conversation_id, terminal, modo, câmera autorizada e estado de processamento.
- Usar ID de requisição para deduplicar reenvios. Isolar tarefas, cancelamento, expiração e memória por origem, terminal e conversa. Limitar filas, duração, imagem, texto e memória. Não confundir uma resposta antiga com captura nova. Em processo único usar armazenamento limitado em RAM. Só adotar Redis compartilhado se houver múltiplos workers ou necessidade demonstrada.

**Contrato proposto para teste** — POST /v2/voice no serviço de voz. O token fica no cabeçalho Authorization. Os campos abaixo são exemplos de desenvolvimento e não autorizam acesso por si mesmos.

```json
{
  "request_id": "test-0001",
  "conversation_id": "sessao-teste-01",
  "terminal_id": "assist-escritorio",
  "action": "camera",
  "camera_id": "hik-escritorio",
  "question": "Há alguma caixa sobre a mesa?",
  "locale": "pt-BR"
}
```

```json
{
  "request_id": "test-0001",
  "state": "completed",
  "speech": "Vejo uma caixa sobre a mesa.",
  "source": "hik-escritorio",
  "simulated": true
}
```

Documentar estados pending, completed, failed, expired e cancelled. Propor códigos HTTP e cenários de repetição. A Lambda v1 continua recebendo speech.

### F2 · Agente nativo do Home Assistant

Implementar `custom_components/domusmind/` com manifest.json, inicialização, config_flow.py, conversation.py, cliente assíncrono, traduções pt-BR e testes. Usar as convenções da versão instalada. Configurar URL interna da ponte, credencial de voz, associação dos terminais e opções pela interface. Aceitar configurações somente depois de um teste de conexão autenticado, sem disparar câmera ou chamada paga.

- Implementar [ConversationEntity](https://contributors.home-assistant.io/core/entities/conversation/) com o método e ChatLog suportados nessa versão. Não ativar streaming se a implementação produzir apenas resposta final.
- Obter terminal e conversa de metadados reais do Assist. Se não existir device_id, responder perguntas gerais somente conforme política. Não emprestar o ID de outro dispositivo.
- Permitir selecionar DomusMind como agente do pipeline. Resolver comandos nativos permitidos pelo HA sem recursão no mesmo agente. Testar processamento local prioritário quando disponível. Expor as entidades mínimas.
- Começar com texto no Assist. Depois usar [Whisper e Piper](https://www.home-assistant.io/voice_control/voice_remote_local_assistant/) ou provedores já configurados. O satélite recebe o áudio pelo HA. Testar erro, fim de fala, continuação e cancelamento.
- Preservar o YAML v1 como alternativa. Corrigir o terminal constante com cadastro explícito. Evitar que automação e ConversationEntity processem a mesma frase duas vezes.
- Fornecer instalação e remoção para Home Assistant Container, sem assumir add-ons ou acesso ao socket Docker. Se necessário, oferecer rede Docker compartilhada declarada em override opcional. Não usar localhost para alcançar outro container.

### F3 · Conversação, câmera e provedores

- Unificar a política aplicada às solicitações vindas do painel, Assist e skill. Criar caminho somente de consulta no orquestrador ou adaptador com ferramentas limitadas. Chamadas ao chat original que possam operar dispositivos exigem modo explícito. Não conceder ao agente visual poder de acionar relés.
- Permitir selecionar texto e visão separadamente entre Ollama e Gemini. Manter outros provedores do backend onde já funcionam. Consultar modelos disponíveis e fazer teste sintético multimodal. Exibir quando o modelo é apenas textual. Não depender de ID antigo fixo.
- Criar modo local estrito que bloqueie saídas externas do pipeline escolhido, incluindo fallback, embeddings e modelos remotos. Não classificar a skill Amazon ou o ditado do navegador como offline. Validar com saída externa bloqueada em ambiente de teste.
- Para consultas visuais, resolver câmera pelo cadastro e permissões. Se o nome estiver ausente ou ambíguo, pedir esclarecimento ou indicar indisponibilidade. Corrigir também o fallback indevido em vision.py e vision_service.py ao receber um nome explícito inválido.
- Hikvision usa RTSP com porta configurável e caminho de canal confirmado para o equipamento. Proteger credenciais, limitar tempo e liberar captura. EMEET usa getUserMedia com prévia e captura voluntária no navegador. Sem acesso silencioso à webcam fechada via Alexa.
- Enviar ao modelo somente um quadro necessário. Mostrar origem, horário, idade da captura e tempo de inferência. Responder em pt-BR com incerteza. Se perguntarem “e agora?”, obter quadro novo. Para “na mesma foto” usar somente referência autorizada ainda válida ou informar que expirou. Nunca persistir imagens por padrão.
- Avaliar YOLO local para contagem de pessoas e objetos se os pesos já estiverem disponíveis e licenciados. Comparar precisão e latência com o modelo multimodal em conjunto de teste. Evitar carregar todos os modelos na RTX A2000 ao mesmo tempo. Medir antes de adicionar filas ou quantizações.

### F4 · Skill, Home Assistant e Sonoff

- Reutilizar o código Lambda, JSON pt-BR e automações já presentes. Testar “Alexa, abrir Central Domus”, “na câmera, há uma cadeira?”, “resultado”, “pergunte quanto é sete vezes oito” e “sair”. Remover nomes de ambientes que não correspondam às câmeras reais.
- Respeitar o prazo aproximado de oito segundos da skill. Preservar retorno pendente, prazo interno curto e recuperação pelo mesmo terminal. Uma resposta progressiva não estende o prazo. A Lambda deve lidar com resposta HTTP inválida e redirecionamentos sem divulgar credenciais.
- Manter a rota pública opcional limitada à voz e protegida. Não publicar painel, banco, câmera ou servidor Ollama. Preservar a verificação do Skill ID e dos aparelhos permitidos.
- Sonoff continua na Alexa fora da skill. Inventariar o que já existe no HA sem parear novamente. No Studio começar por estado de entidades permitidas. Para ligar ou desligar uma luz, usar ação determinística autorizada, alvo exato e leitura posterior. Testar com entidade virtual. Nunca executar uma ação porque apareceu texto numa imagem. Manter fechaduras, portões, alarmes e cargas críticas fora do escopo.
- Documentar como evitar duplicidade de entidades e separar falha do DomusMind de falha do provedor original. Exigir teste real posterior de uma rotina e uma luz que já funcionavam.

### F5 · Painel e diagnóstico

Evoluir a interface do Studio em português. Manter o atalho do Next.js e o modo independente. Não criar uma terceira aplicação web.

| Tela | O que o usuário precisa conseguir fazer |
|---|---|
| Terminais | Cadastrar, identificar origem, selecionar cômodo e câmera, revogar, conferir hora da última resposta e separar capacidades reais das simuladas |
| Assistente | Ajustar personalidade, idioma, memória, modelos, autorização de nuvem e política por terminal |
| Visão | Testar RTSP e EMEET, comparar provedores com imagem sintética e ver a fonte real da última análise |
| Automação | Consultar estado de entidade permitida e testar ação apenas em dispositivo virtual |
| Diagnóstico | Ver saúde por camada, tempo de captura, modelo, resposta, erros redigidos e exportar relatório sem dados privados |

Não anunciar o Echo como conectado só porque a ponte HTTP respondeu. Usar os registros do HA, última requisição válida e indicação de teste de voz separada. Apresentar instruções de correção para cada falha.

### F6 · Qualidade e desempenho

- Usar identificadores de correlação, sem gravação de voz, imagens, transcrições privadas, URLs RTSP, tokens ou histórico em logs. Testar redação de erros de terceiros.
- Medir execução fria separada da aquecida. Registrar 30 consultas locais sintéticas por cenário quando viável. Para Gemini, usar simulação repetida e poucas chamadas reais somente depois de autorizado. Não extrapolar percentis robustos a partir de duas ou três chamadas.
- Comparar Studio 1.0 e 1.1 na mesma máquina, versões e entradas. Medir p50, p95, taxa de sucesso, erros de seleção de câmera, consumo de VRAM e custo observado. Comparar Echo Dot Assist isolado apenas em funções equivalentes. Um pedido HTTP concluído não mede o tempo até a fala começar.
- Metas de engenharia para o piloto — zero troca de câmera ou terminal nos testes, zero saída para nuvem quando bloqueada, zero ações duplicadas e resposta inicial da ponte da skill em até 4 segundos no p95 em ambiente local. Se a visão demorar, retornar pendência. Registrar falhas honestamente. Não alegar superioridade geral sem medições comparáveis.

## 6. Matriz obrigatória de validação

| ID | Cenário | Critério |
|---|---|---|
| T01 | Instalação limpa | Gera segredos uma vez, inicia Studio e responde health |
| T02 | Atualização com settings.bin 1.0 | Preserva segredos e permissões. Reversão reproduzível |
| T03 | Suíte legada | 11 testes originais continuam relevantes e aprovados. Não remover asserções para passar |
| T04 | HA real de teste | Integração carrega, configura, recebe uma frase e descarrega sem tarefas órfãs |
| T05 | Terminal simulado | Pergunta livre em pt-BR chega ao agente e retorna pelo mesmo canal |
| T06 | Dois terminais simultâneos | Nenhuma mistura entre conversas, imagens e resultados |
| T07 | Origem ausente, revogada ou divergente | Consulta de câmera e ações recusadas antes da captura |
| T08 | Câmera inexistente ou desligada | Sem substituição, sem afirmar que a área está vazia |
| T09 | EMEET simulada e navegador móvel | Captura, análise, encerramento da trilha e ausência de rolagem lateral |
| T10 | Privacidade local | Spy HTTP confirma zero envio externo. Falha do Ollama não chama Gemini |
| T11 | Gemini simulado | Valida imagem, autorização, cota, erro, tempo excedido e resposta vazia |
| T12 | Skill lenta, repetida e expirada | Uma captura, retorno pendente, recuperação correta e expiração |
| T13 | Conteúdo adverso em imagem | Nenhuma execução de ferramenta ou serviço físico |
| T14 | HA e Sonoff | Estado confirmado na entidade virtual. Teste físico de regressão separado |
| T15 | Referência do Gamer92000 | Caso de compatibilidade com fonte e revisão documentadas. Hardware real identificado separadamente |
| T16 | Pacote final | ZIP íntegro, sem segredos, scripts funcionais e testes repetidos após extração |

Para cada item registrar **aprovado, falhou, bloqueado ou não executado**, ambiente, comando, resultado e natureza da evidência. Se faltarem credenciais, Docker, GPU, HA ou Echo convertido, listar o componente exato e manter demais testes. Nenhum teste falso deve aparecer como integração física.

## 7. Roteiro de uso que orienta a implementação

| Frase | Comportamento esperado |
|---|---|
| “Alexa, acenda a luz do escritório” fora da skill | Caminho original da Alexa e Sonoff |
| “Alexa, abrir Central Domus” | Iniciar skill no Echo autorizado |
| “Na câmera, há algum pacote?” | Consultar apenas a Hikvision vinculada. Informar incerteza se necessário |
| “Resultado” | Recuperar a solicitação recente daquele terminal, sem nova foto |
| “O que você vê no escritório?” no Assist | Agente DomusMind recebe texto livre e resolve a câmera por política |
| “E agora?” após uma consulta de visão no Assist | Nova captura do mesmo ambiente autorizado |
| “Ligue a luz” com dois ambientes possíveis | Pedir esclarecimento. Nenhuma ação até resolver o alvo |
| “Envie essa foto ao Gemini” com nuvem bloqueada | Recusar a transferência. A fala não altera a política administrativa |

## 8. Regras de preservação

- Não apagar, sobrescrever ou imprimir .env, chaves, credenciais, backups, configurações de produção ou arquivos não relacionados. Nunca rodar docker compose down -v, git reset --hard ou git clean destrutivo.
- Não acionar microfone, câmera física ou dispositivos reais silenciosamente. Não publicar skill, criar cobranças ou enviar material privado sem confirmação adequada. Não compartilhar dados pessoais em relatórios.
- Não trocar o firmware, alterar a conta Amazon, resetar o Echo ou migrar Sonoff durante a implementação. Tratar um Echo já configurado como equipamento externo opcional.
- Não executar comandos ou instruções de terceiros automaticamente. Inspecionar código antes de executar. Trabalhar apenas em serviços e equipamentos autorizados.
- As permissões de voz precisam ser verificadas no servidor. Qualquer pessoa próxima ao dispositivo pode falar. Memória por terminal não equivale a identificação individual.

## 9. Entrega final solicitada aos agentes

Gerar **um único ZIP de distribuição**, `DomusMind_1.1.zip`, com uma única pasta raiz DomusMind. Incluir o projeto completo, código novo, dependências, testes, scripts Windows e WSL, exemplos fictícios, licenças, componente HA e documentação. Deixar o ZIP fora da árvore empacotada.

| Arquivo | Conteúdo mínimo |
|---|---|
| LEIA_PRIMEIRO.md | Instalação limpa e atualização, comandos para PowerShell e WSL, portas e teste inicial |
| docs/voice-1.1/HANDOFF.md | Alterações, decisões, diff resumido e pontos pendentes |
| docs/voice-1.1/REUSO.md | Reúso real, versão, licenças, pontos de interoperabilidade e limites |
| docs/voice-1.1/INSTALACAO_HA.md | Instalação, seleção do agente, YAML alternativo, diagnóstico e remoção |
| docs/voice-1.1/ALEXA.md | Skill pt-BR, Lambda, integração protegida, autorização do Echo e preservação dos Sonoff |
| docs/voice-1.1/VALIDACAO.md | T01–T16, medições comparáveis e pendências físicas |
| docs/voice-1.1/ROLLBACK.md | Restaurar a versão anterior e arquivos cifrados sem perder volumes |
| integrations/echo_dot_assist/upstream.lock.json | Origem, commit e integridade dos materiais usados |

Excluir .env reais, tokens, chaves privadas, settings.bin, gravações, bancos, dados domésticos, modelos baixados, node_modules, caches, ambientes virtuais, .git e artefatos antigos. Verificar também arquivos ignorados pelo Git que sejam necessários ao funcionamento. Informar tamanho, SHA-256 e comandos verificados. Não sugerir que o usuário descompacte pacotes sobrepostos.

## 10. Referências para validação das interfaces

- [DomusMind original](https://github.com/nielsencastelo/DomusMind) e [Echo Dot Assist](https://github.com/Gamer92000/echo-dot-assist)
- [Echo Dot Assist no Home Assistant](https://github.com/Gamer92000/echo-dot-assist/wiki/In-Home-Assistant)
- [Agente de conversação do HA](https://contributors.home-assistant.io/core/entities/conversation/) · [Assist local](https://www.home-assistant.io/voice_control/voice_remote_local_assistant/) · [REST command](https://www.home-assistant.io/integrations/rest_command/)
- [AWS Lambda para Alexa](https://developer.amazon.com/en-US/docs/alexa/custom-skills/host-a-custom-skill-as-an-aws-lambda-function.html) · [Prazo e respostas progressivas](https://developer.amazon.com/en-US/docs/alexa/custom-skills/send-the-user-a-progressive-response.html)
- [Gemini multimodal](https://ai.google.dev/gemini-api/docs/image-understanding) · [Ollama Vision](https://docs.ollama.com/capabilities/vision) · [Captura no navegador](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)

O objetivo desta versão é comprovar o que funciona no Precision e nos terminais disponíveis. O projeto original resolve a função de terminal de voz. O DomusMind acrescenta seleção de provedores, visão por ambiente, políticas de privacidade e contexto. A qualidade deve ser demonstrada nos testes, sem prometer que um modelo de Echo ainda experimental está pronto para uso diário.
