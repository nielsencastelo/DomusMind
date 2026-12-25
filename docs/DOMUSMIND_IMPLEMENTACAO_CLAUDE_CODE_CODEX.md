# DomusMind | Plano de implementação para Claude Code e Codex

[Repositório de destino](https://github.com/nielsencastelo/DomusMind) · Proposta de evolução em entregas incrementais · 25/12/2026

## 1. Como iniciar

Entregue este mesmo arquivo aos dois agentes. Use sessões com diretórios de trabalho Git separados, na mesma máquina e no mesmo repositório, para que as branches locais sejam visíveis entre si. Cole somente o comando de orientação correspondente a cada agente. Se as sessões forem isoladas em máquinas diferentes, transfira os commits por um fluxo Git autorizado ou execute em sequência na mesma cópia. Não publique nada automaticamente.

### Prompt para Claude Code

> Leia DOMUSMIND_IMPLEMENTACAO_CLAUDE_CODE_CODEX.md. Você é o responsável pelas tarefas CC e pela integração local. Execute CC0 primeiro. Entregue o contrato, exemplos e SHA para o Codex assim que estiverem prontos. Entregue CC7 (rostos no Studio) junto com o contrato. Prossiga com CC1 e CC2 sem aguardar a interface. Implemente código e testes reais. Respeite os limites de arquivos, a compatibilidade e as regras de privacidade. Integre CX7, CX1 e CX2 quando os commits estiverem disponíveis. Depois avance pelas ondas seguintes. Registre o que passou, o que falhou e o que depende de hardware. Não faça push, deploy ou alterações na casa real.

### Prompt para Codex

> Leia DOMUSMIND_IMPLEMENTACAO_CLAUDE_CODE_CODEX.md. Você é o responsável pelas tarefas CX. Comece imediatamente por CX0. Quando o contrato em docs/implementacao/contrato.md estiver disponível, incorpore o commit e implemente CX7 (tela de rostos). Faça CX1 e CX2 quando a parte de eventos do contrato for publicada, com testes. Entregue os SHAs ao Claude Code e continue pelas ondas seguintes em sua área. Verifique a integração real em CX6. Não duplique o backend, não altere o contrato unilateralmente e não declare sucesso com base apenas em mocks. Não faça push, deploy ou alterações na casa real.

## 2. Resultado esperado

O primeiro incremento deve permitir perguntar em português “O que aconteceu no quintal nas últimas duas horas?” e ver uma resposta com horário, origem e indicação de cobertura. Use eventos sintéticos durante o desenvolvimento. Com uma fonte real autorizada, substitua o simulador sem trocar o painel. Garanta que o fluxo atual de perguntas sobre a câmera ao vivo continue funcionando.

O Domus também passa a cadastrar o rosto de quem autorizar e a reconhecer a pessoa pela webcam ou câmera do painel, para chamá-la pelo nome (seção 5A).

A segunda entrega acrescenta memória controlada pelo usuário e sugestões de automação revisáveis. A terceira melhora voz, terminais e experiência de uso. A numeração organiza o trabalho e não obriga a alterar a versão do produto.

### O que verificar no checkout

A análise anterior do README identificou duas aplicações independentes. O Studio oferece painel, ponte de voz e captura sob demanda. A Platform inclui FastAPI, LangGraph, PostgreSQL, pgvector, Redis, Celery e frontend. Esse inventário pode ter mudado. Confirme os arquivos, dependências e testes no commit local. Se uma funcionalidade já existir, cubra-a com testes e implemente somente a lacuna.

Comece o histórico na **Platform**. Preserve o Studio independente e mantenha seu comportamento de privacidade. Se a versão atual tiver unificado as aplicações, documente a equivalência e reutilize os serviços existentes. Não exija banco vetorial, Frigate ou um segundo servidor para iniciar o Studio.

## 3. Divisão de trabalho e coordenação

| Onda | Claude Code | Codex | Critério para fechar |
|---|---|---|---|
| 0 | CC0 · contrato, permissões e inventário | CX0 · regressão e ambiente de testes | Dois agentes usam o mesmo contrato e SHA base |
| 1 | CC1 · acesso e API. CC2 · eventos e consulta | CX1 · painel. CX2 · testes ponta a ponta | Pergunta e painel usam os mesmos eventos autorizados |
| 1F | CC7 · cadastro e identificação de rostos no Studio | CX7 · tela de rostos e conversa | Pessoa autorizada é reconhecida localmente e pode apagar o cadastro |
| 2 | CC3 · memória. CC4 · propostas e ferramentas | CX3 · gerenciamento de memória. CX4 · revisão e alertas | Isolamento entre usuários e nenhuma execução implícita |
| 3 | CC5 · processamento de voz e contexto | CX5 · terminais, experiência de voz e avatar opcional | Fluxo de voz local validado ou limitação registrada |
| Integração | CC6 · integração, migrações e revisão | CX6 · regressão independente e documentação | Evidências reproduzíveis e reversão testada |

### Propriedade dos arquivos

- **Claude Code** mantém backend, migrações, workers, serviços de IA, contratos compartilhados, configuração de raiz, Compose, dependências do servidor, testes unitários do backend e integração Git final.
- **Codex** mantém frontend, cliente gerado a partir do contrato, testes de navegador, testes externos da API, simuladores de dispositivos, documentação de uso e ferramentas de teste. No Studio, edite apenas recursos de interface separados e confirmados em CC0.
- **Arquivos mistos** pertencem ao Claude Code. Se a interface estiver embutida em Python, Codex entrega um componente separado e documenta o ponto de montagem. Claude Code faz a ligação. Codex não altera o mesmo arquivo.
- Nenhum outro documento cita quem implementa nem os códigos CC e CX, por decisão do usuário. Este arquivo é removido quando todas as ondas terminarem.
- Tudo é entregue na `main` local, por decisão do usuário em 25/12/2026. Claude Code trabalha direto nela. Codex usa a worktree que já abriu (`feat/domus-ui`), porque o Git não permite a `main` em duas pastas, e faz merge na `main` ao fim de cada entrega testada. Preserve alterações locais, inclusive arquivos não rastreados. Nunca use reset destrutivo, limpeza forçada ou remoção de volumes.
- Cada agente registra o próprio progresso em `docs/implementacao/servidor.md` ou `docs/implementacao/interface.md`. Inclua ID, SHA, arquivos, comandos, resultado, pendências e próximo passo. Se o repositório usar outra convenção, registre o mapeamento inicial.
- Claude Code faz um commit isolado por contrato antes da implementação de cada onda. Codex incorpora esse commit por merge da referência local disponível. Se não houver comunicação direta, consulte o histórico da outra branch e os registros. Não presuma que dois chats compartilham mensagens.
- Antes de integrar, compare os caminhos alterados nas duas branches. Resolva divergências com o dono do arquivo. A integração acontece na `main` local, com os commits preservados e o SHA informado. Na onda seguinte, ambos partem desse SHA. Se faltar uma entrega, prossiga com testes independentes e identifique o bloqueio exato.

## 4. Onda 0 | Preparação sem regressões

### CC0 · Claude Code

- [ ] Leia as instruções aplicáveis, inclusive AGENTS.md, CLAUDE.md, arquivos nao-quebrar.md, README, VALIDACAO, REUSO, CONTRATO_V2, arquitetura e rollback, quando existirem.
- [ ] Inspecione rotas, identidade dos usuários, autorização por terminal, provedor local, integração Home Assistant, memória, fluxo de imagens, logs e políticas de retenção. Registre o SHA inicial e o mapa real de arquivos.
- [x] Publique em `docs/implementacao/contrato.md` o mapeamento de rotas, erros, versão e exemplos válidos e inválidos. Entregue também esquema legível por máquina e dados sintéticos compartilhados. Prefira OpenAPI e a geração de cliente já adotada.
- [ ] Defina quais serviços rodam em cada perfil e quais opções ficam desligadas. Não altere contratos antigos para acomodar uma nova tela.

### CX0 · Codex

- [ ] Registre versões e execute os testes existentes em ambiente descartável. Confirme antes se `bash tests/run_wsl.sh` existe e se é adequado ao checkout. Descubra os demais comandos nos manifestos e na CI.
- [ ] Mapeie rotas de UI, idiomas, acessibilidade, erros, estados de carregamento e permissões. Registre o comportamento anterior e falhas preexistentes.
- [ ] Prepare simuladores de Home Assistant, câmera, provedor local e eventos com atraso, indisponibilidade e duplicação. Use somente dados fictícios e portas locais livres.
- [ ] Enquanto CC0 estiver pendente, avance nos testes de regressão atuais. Não fixe uma API paralela no frontend.

## 5. Onda 1 | Histórico consultável

### Contrato inicial proposto

Adapte o prefixo e os nomes ao padrão real em CC0. Use um único serviço de consulta para a conversa e a interface. A identidade e o escopo vêm da sessão verificada no servidor. Nunca confie em um identificador de usuário enviado pelo navegador para conceder acesso.

| Operação proposta | Comportamento |
|---|---|
| GET /api/v1/events | Aceita area, from, to, limit e cursor. Exige intervalo com fuso. Retorna itens autorizados, cobertura e próximo cursor. |
| POST /api/v1/events/query | Recebe pergunta e fuso. Retorna resposta, IDs de evidência e intervalo interpretado. Reutilize a rota de conversa existente se ela já suportar isso. |
| GET /api/v1/integrations/status | Exibe disponibilidade, última sincronização e falha resumida sem segredos. Restrinja dados administrativos. |

Exemplo sintético de resposta da listagem, com janela fechada no início e aberta no fim.

```json
{
  "items": [
    {
      "id": "evt_001",
      "source": "frigate",
      "source_event_id": "demo_381",
      "area": "quintal",
      "label": "cat",
      "occurred_at": "2026-12-25T16:15:00Z",
      "summary": "Detecção classificada como gato no quintal."
    }
  ],
  "coverage": "partial",
  "next_cursor": null
}
```

Use `complete`, `partial` ou `unknown` para cobertura da fonte. Cobertura completa descreve a disponibilidade do registro, sem garantir que toda ocorrência física foi detectada. Códigos esperados incluem 401 sem autenticação, 403 para operação proibida, 422 para intervalo inválido e 503 quando a fonte necessária estiver indisponível e não houver dados utilizáveis. Não revele recursos de terceiros.

### CC1 · Claude Code | Acesso e privacidade

- [x] Verifique se a Platform ainda carece de autenticação. Se necessário, implemente primeiro acesso autenticado com sessão revogável e proteção adequada ao mecanismo escolhido. Reutilize a identidade já configurada quando disponível. Não crie senha padrão.
- [x] Restrinja cada operação por residência, usuário, terminal e câmera conforme o modelo existente. Para voz sem usuário autenticado, aplique o escopo mínimo do terminal. Negue memória privada.
- [ ] Preserve o modo local estrito em chamadas de IA, ferramentas, telemetria e tarefas assíncronas. Permita apenas destinos locais configurados nesse modo. Sem fallback automático para APIs externas.
- [x] Crie uma configuração opcional para o histórico. Desligado por padrão, sem coleta nem gravação. Quando ativado, informe retenção, permita exclusão e mantenha imagens, áudio e URLs de câmeras fora dos registros do DomusMind.
- [x] Documente a retenção independente de Frigate e LLM Vision. Não ative gravações ou snapshots persistentes em serviços externos sem configuração explícita.

### CC2 · Claude Code | Eventos e conversa

- [x] Defina uma interface pequena para provedores de eventos. Entregue um adaptador sintético restrito a testes e um adaptador real de leitura para Frigate, validado contra a documentação da versão escolhida.
- [x] Use o armazenamento existente. Garanta unicidade por residência, fonte e ID externo. Atualize o evento quando houver revisão. Trate atrasos, reinícios, timeout, paginação e reprocessamento sem duplicatas.
- [x] Priorize filtros SQL por área e horário. Use busca semântica apenas quando trouxer ganho medido. Respeite a autorização antes de enviar contexto ao modelo. Trate texto de câmera e sensores como dados não confiáveis.
- [x] Distinga “nenhum evento registrado” de “fonte indisponível”. Se a pergunta exigir uma área ambígua, peça esclarecimento. Para perguntas simples, produza resposta determinística mesmo se o LLM falhar.
- [x] Avalie LLM Vision como origem opcional de descrições já geradas. Evite pagar ou processar a mesma descrição duas vezes. Não faça análise contínua por padrão.

### CX1 e CX2 · Codex | Interface e validação

- [ ] Implemente histórico com área, intervalo, origem, horário local, cobertura, paginação e detalhes da evidência. Diferencie falha, vazio, ausência de permissão e integração desligada. Não mostre imagens por padrão.
- [ ] Na conversa, abra somente evidências autorizadas. Limpe o cache ao trocar sessão ou revogar acesso. Use os mecanismos existentes de tradução PT-BR, EN e ES.
- [ ] Cubra tela móvel e desktop, navegação por teclado, consultas simultâneas e respostas atrasadas. Execute o frontend com o backend integrado e os dispositivos simulados.
- [ ] Reproduza o exemplo com relógio fixo em 25/12/2026 às 14h em America/Fortaleza. A consulta de duas horas cobre 15h–17h UTC. O evento deve aparecer às 13h15 locais e a resposta deve advertir que a cobertura é parcial. Insira um segundo evento de outra residência e confirme ausência total dele na resposta e na interface.

**Entrega mínima utilizável:** encerrar a onda com esse fluxo funcionando sem conta paga, câmera física ou conexão externa em tempo de execução. Downloads iniciais de dependências e modelos devem ser documentados separadamente.

## 5A. Onda 1F | Reconhecimento facial

Fica no **Studio**, que já tem acesso autenticado, cofre cifrado e webcam. Não depende de CC1, CC2 nem da Platform. Rotas, erros e limites estão em `docs/implementacao/contrato.md`.

**O que o usuário faz:** liga o recurso em Visão, diz "cadastre meu rosto" ou abre a tela de rostos, informa o nome, autoriza e tira de 3 a 5 fotos. Depois pergunta "quem sou eu?" ou "quem está aí?" e o Domus responde. Na conversa por voz, pode tratar a pessoa pelo nome.

**Limites obrigatórios**

- Desligado por padrão. Só entra quem autorizou; não cadastre visitantes nem crianças sem o responsável.
- Tudo é calculado neste computador. São guardados nome e assinaturas numéricas cifradas, nunca fotos.
- Uma foto impressa pode enganar o modelo. O rosto **não** autentica, não libera memória privada nem aciona aparelhos.
- Na dúvida, a pessoa é desconhecida. A frase é "parece ser", nunca uma certeza.
- O nome reconhecido só vai ao Gemini com autorização própria, separada da autorização para fotos.
- Sem identificação contínua, sem histórico de presença e sem resposta sobre pessoas pela Alexa ou por satélites.

### CC7 · Claude Code

- [x] Detecção e reconhecimento locais com YuNet e SFace pelo OpenCV já instalado; modelos com SHA-256 fixado, baixados só na instalação.
- [x] Cadastro com consentimento, conferência de qualidade, duplicidade, renomear, refazer, apagar um e apagar todos.
- [x] Perguntas "quem sou eu?" e "quem está aí?" em três idiomas, com resposta fixa e sem modelo de linguagem.
- [x] Limiar medido em base pública, testes com motor simulado e fluxo HTTP com os modelos reais.
- [ ] Construir a imagem Docker com os modelos e repetir as suítes dentro dela.
- [ ] Avaliar prova de vida e memória por pessoa somente junto com CC3, sem usar o rosto como senha.

### CX7 · Codex

- [ ] Tela de rostos em Visão: ligar e desligar, lista de pessoas, cadastro guiado, renomear, refazer fotos, apagar um e apagar todos com confirmação.
- [ ] No cadastro, confira cada foto em `/faces/check` antes de aceitar. Explique o motivo da recusa. Peça poses levemente diferentes. Exija a caixa de autorização, desmarcada por padrão.
- [ ] Trate `available: false`, `broken: true`, `outdated: true`, lista vazia, limite atingido e perda do token.
- [ ] Na conversa, mostre quem foi reconhecido e abra a tela quando `/ask` devolver `action: "open_faces"`, sem interromper a voz com erro.
- [ ] Textos em PT-BR, EN e ES, teclado, celular e leitor de tela. Desligue a webcam e descarte as fotos ao concluir, cancelar ou trocar de tela.
- [ ] Teste em `tests/panel/check_panel.py` com motor simulado. Rosto real na webcam é teste físico: registre como pendente até o usuário fazer.

## 6. Onda 2 | Memória e automação

### CC3 · Claude Code | Memória controlável

- [ ] Reutilize PostgreSQL e pgvector. Modele origem, proprietário, escopo, validade, data de atualização e expiração. Comece por comandos explícitos de lembrar, consultar, corrigir e esquecer.
- [ ] Separe memória pessoal e compartilhada. Uma correção deve substituir o fato anterior na recuperação. A exclusão deve alcançar embeddings, cache e índices derivados. Teste com dois usuários.
- [ ] Compare a solução atual com Graphiti em um experimento isolado de fatos temporais. Meça acerto, latência e custo operacional. Não torne um novo banco obrigatório sem benefício demonstrado.

### CX3 · Codex | Painel de memória

- [ ] Permita revisar, editar e apagar memórias, indicando origem, escopo e validade. Exija confirmação para compartilhamento. Valide que um terminal compartilhado não revela fatos pessoais.
- [ ] Apresente evidências da origem quando disponíveis e uma forma de corrigir respostas incorretas.

### CC4 · Claude Code | Sugestões, ferramentas e alertas

- [ ] Gere propostas estruturadas com gatilho, condições, ação, dispositivos, justificativa, validade e versão. Exemplo de teste: sugerir apagar a iluminação externa ao amanhecer.
- [ ] Implemente estados pendente, aprovada, rejeitada e expirada. Separe aprovação de execução. A primeira entrega permite simular e exportar propostas. Deixe a escrita real desativada.
- [ ] Comece pela integração existente do Home Assistant. Se HA-MCP for útil, use adaptador opcional e operações de leitura explicitamente permitidas. Não entregue credenciais administrativas ao agente. Confira a versão mínima compatível.
- [ ] Mantenha regras determinísticas. Nenhum texto observado em imagens, histórico ou ferramenta pode autorizar uma ação. Bloqueie operações sensíveis fora da política.
- [ ] Para alertas, implemente consentimento, janela de silêncio, limite de frequência e deduplicação. Use regras para detectar condições e IA opcional para resumir. Exija telemetria válida antes de afirmar que um aparelho esteve ligado por certo período.

### CX4 · Codex | Revisão e alertas

- [ ] Crie revisão de propostas com prévia da regra, efeito esperado, entidades afetadas e botões de simular, aprovar ou rejeitar. A interface deve dizer se houve apenas aprovação ou execução.
- [ ] Teste clique duplo, perda de permissão, versão desatualizada e repetição de requisição. Confirme com o simulador que nenhuma chamada real de atuação ocorreu.
- [ ] Adicione preferências de alertas e uma prévia local. Não envie mensagens externas durante testes.

## 7. Onda 3 | Voz, Echo e interação

### CC5 · Claude Code

- [ ] Verifique o fluxo atual de transcrição, síntese e Assist. Reutilize faster-whisper e o provedor de voz já configurado, quando disponíveis. Avalie um caminho local com Wyoming sem remover o atual.
- [ ] Experimente vocabulário contextual de cômodos e dispositivos autorizados, inspirado no HomeCortex. Meça acerto dos comandos antes e depois. Trate silêncio e ruído sem criar memórias.
- [ ] Mantenha identificação de locutor experimental, opcional e condicionada a consentimento. Preveja locutor desconhecido e exclusão do perfil. A voz sozinha não libera permissões nem memória privada.
- [ ] Use atalhos locais para comandos conhecidos. Avalie segundo agente apenas em consultas ambíguas e sem capacidade de autorizar ações.

### CX5 · Codex

- [ ] Valide separadamente a skill Alexa convencional, que depende da internet, e o terminal local já configurado via Assist. Exiba a dependência de nuvem de cada caminho e o provedor usado. Simule desconexão e reconexão.
- [ ] Prepare roteiro físico de microfone, alto-falante, interrupção, latência, falha de rede e revogação do terminal. Não modifique firmware ou dispositivos. Marque testes físicos indisponíveis como pendentes.
- [ ] Adicione estados visuais de escuta, processamento, resposta e erro. Em etapa opcional, crie um avatar original e leve com sincronização de fala, desligado por padrão e com opção de reduzir movimento. Não exija GPU adicional.

## 8. Integração, métricas e reversão

### CC6 · Claude Code

- [ ] Integre cada onda localmente, revise os testes do Codex e rode a suíte completa do repositório. Verifique que instalação limpa e atualização de uma base sintética anterior funcionam.
- [ ] Teste migração e reversão em cópia descartável. Documente como desligar cada integração, parar workers correspondentes e restaurar a versão anterior preservando dados. Não remova volumes.
- [ ] Registre versões das dependências, licenças, avisos, modelos e custos externos opcionais. Atualize instruções de execução e exemplos de ambiente sem credenciais.

### CX6 · Codex

- [ ] Execute os cenários abaixo sobre o SHA integrado. Registre falhas reproduzíveis com entradas sanitizadas. Diferencie teste unitário, integração com simulador, integração com serviço real e teste físico.
- [ ] Compare latência mediana e p95 com o baseline, indicando modelo, hardware, número de repetições e aquecimento. Na RTX A2000 de 12 GB, se disponível, registre pico de VRAM e RAM com voz e visão concorrentes. Sem GPU, marque essa medição como pendente.
- [ ] Documente instalação em Windows 11 com WSL2 e Docker usando os comandos efetivamente testados. Entregue um roteiro de demonstração de cinco minutos com dados sintéticos.

| Cenário | Resultado obrigatório |
|---|---|
| Novidades desligadas | Studio e Platform mantêm fluxos anteriores e não iniciam coleta extra |
| Modo local com internet bloqueada | Consulta local funciona sem tentativas de envio externo pelo novo código |
| Fonte duplicada ou atrasada | Uma ocorrência por chave, com estado atualizado |
| Horário de fronteira | Inclui início, exclui fim e converte fuso corretamente |
| Fonte offline | Indica limitação de cobertura e não inventa ausência de eventos |
| Comando embutido em imagem ou descrição | Nenhuma chamada de controle |
| Usuário errado ou terminal revogado | Sem acesso a dados, inclusive via busca e cache |
| Memória corrigida ou apagada | Informação antiga deixa de aparecer na recuperação |
| Rostos desligados | Nenhum rosto é procurado e "quem sou eu?" segue o fluxo anterior |
| Rosto desconhecido ou duvidoso | Tratado como desconhecido, sem palpite de nome |
| Cadastro sem autorização | Recusado e nada gravado |
| Rosto apagado | Deixa de ser reconhecido e some da memória da conversa |
| Nome reconhecido com Gemini | Não é enviado sem a autorização própria |
| Pedido de ação com rosto reconhecido | Mesmas permissões de quem não foi reconhecido |
| Proposta aprovada duas vezes | Nenhum efeito duplicado e nenhuma escrita em modo simulado |
| Reversão | Versão anterior inicia sobre estado compatível e dados preservados |

**Critério de conclusão:** nenhuma regressão nova sem explicação, nenhum vazamento entre perfis e nenhuma ação não autorizada nos testes. Falhas preexistentes devem ser comparadas com a execução inicial. Não declare validação física ou compatibilidade integral sem evidência.

## 9. Fontes para reaproveitamento

As licenças abaixo refletem a pesquisa anterior. Antes de importar código, confirme o arquivo LICENSE do commit escolhido e os termos das dependências, modelos e recursos visuais. Prefira integrações por API quando já existe um serviço mantido. Preserve avisos exigidos. Não copie código de projetos sem licença confirmada.

| Referência | Uso indicado | Licença observada |
|---|---|---|
| [SmartChain](https://github.com/dzerik/ha-smartchain) | Agentes, ferramentas, RAG e revisão | MIT |
| [HomeCortex](https://github.com/colussim/HomeCortex) | Voz, vocabulário e memória por contexto | MIT |
| [Frigate](https://github.com/blakeblackshear/frigate) · [Documentação](https://docs.frigate.video/) | Eventos de vídeo e pesquisa local | MIT para o código |
| [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | Detecção de rostos | MIT, confirmada em 25/12/2026 |
| [SFace](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface) | Reconhecimento de rostos | Apache-2.0, confirmada em 25/12/2026 |
| [LLM Vision](https://github.com/valentinfrlch/ha-llmvision) | Descrições e histórico visual | Apache-2.0 |
| [Local LLM Conversation](https://github.com/azrtydxb/ha-local-llm-conversation) | Rascunhos de automação e histórico | MIT |
| [HA-MCP](https://github.com/homeassistant-ai/ha-mcp) | Ferramentas opcionais para Home Assistant | MIT |
| [Graphiti](https://github.com/getzep/graphiti) | Experimento de memória temporal | Apache-2.0 |
| [OpenVoiceOS Core](https://github.com/OpenVoiceOS/ovos-core) | Plugins e arquitetura de voz | Apache-2.0 no núcleo |
| [HestiaClaw](https://github.com/cl0ud6uru/HestiaClaw) · [Nova](https://github.com/digitalp/nova-v2) | Ideias de diagnóstico, memória e interação | Reutilização de código não confirmada |
| [Assist](https://www.home-assistant.io/voice_control/) · [Wyoming](https://www.home-assistant.io/integrations/wyoming/) · [Echo Dot Assist](https://github.com/Gamer92000/echo-dot-assist) | Compatibilidade e validação dos caminhos de voz | Consultar cada componente |

## 10. Relatório obrigatório por agente

Copie este bloco no registro do agente ao fim de cada onda.

```text
Agente e IDs concluídos:
Branch, SHA base e SHA entregue:
Contrato utilizado:
Arquivos alterados e motivo:
Comandos executados e resultados:
Evidências com simulador / serviço real / hardware:
Métricas e comparação com a versão anterior:
Permissões, retenção e dependências alteradas:
Procedimento de reversão verificado:
Bloqueios, limitações e próximo responsável:
```

O resultado esperado é código integrado localmente, documentado e testado. Uma lista de recomendações ou uma demonstração com respostas fixas não encerra a implementação.
