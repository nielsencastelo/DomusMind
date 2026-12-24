# DomusMind Studio 1.1 · Voz e automação

**Alexa sem AWS nem Cloudflare:** [site na KingHost](../docs/kinghost/README.md), no lugar das etapas 5 e 6.

Guias curtos: [Home Assistant](../docs/voice-1.1/INSTALACAO_HA.md) · [Alexa](../docs/voice-1.1/ALEXA.md) ·
[contrato da ponte](../docs/voice-1.1/CONTRATO_V2.md). Este arquivo detalha as etapas externas.

## 1 · Teste no Precision antes de abrir a skill

No Studio selecione modelos, confirme uma pergunta e uma captura reais e salve. Ative a ponte de voz. Habilite a consulta à Hikvision por voz apenas se concordar que qualquer pessoa perto do Echo autorizado possa ouvir a descrição. Os dois controles começam desligados.

No diretório studio use Python local no host (py -3 no Windows ou python3 no WSL).

```bash
python3 test_voice_local.py ask
python3 test_voice_local.py camera "Há alguma caixa na imagem?"
python3 test_voice_local.py result
```

Antes do primeiro Echo, o teste sem cadastro aceita texto local. A opção camera pede autorização e não captura nada. Para testar visão, cadastre o hash SHA-256 de `local-dm-test` como Echo de teste e vincule uma câmera sintética. Após o primeiro cadastro, dispositivos fora da lista recebem 403, inclusive após excluir o último Echo. O script usa VOICE_TOKEN de studio/.env, separado de ADMIN_TOKEN. O Echo recebe só texto, nenhuma foto. Uma consulta usa até 3,4 segundos antes de devolver uma mensagem de espera. A tarefa tem limite lógico de 35 segundos. Diga “resultado” antes de completar 50 segundos desde a consulta. Se a sessão expirar, abra de novo. Use o mesmo Echo. Cada terminal mantém apenas seu resultado mais recente. Não habilite múltiplos workers.

## 2 · Escolha de terminal

**Echo Dot 4 original** — preserve o software e os vínculos atuais. Diga “Alexa, abrir Central Domus” e depois “na câmera, quantas pessoas estão visíveis?” ou “pergunte por que o céu é azul”. Diga “sair” antes de comandos Sonoff. Teste a pronúncia no simulador pt-BR. Não é substituição da palavra de ativação. Esta via usa Amazon, AWS e o proxy externo, inclusive quando o modelo é local. Para montar a skill, use as etapas 5 e 6 abaixo. Todos os arquivos JSON, Lambda e YAML ficam em studio/integrations. Os segredos desta instalação ficam em studio/.env.

**Satélite do Home Assistant** — aproveite a integração por protocolo do Echo Dot Assist, sem instalar código de firmware no Precision. O satélite já funcional pode ser ligado ao Assist pelo ESPHome e as frases do HA acionam o Studio. A etapa 8 é independente da Lambda. Os dois terminais podem coexistir. Não é necessário usar o Echo Dot Assist para configurar a skill. Não há imagem de firmware neste pacote.

## 3 · Configuração da câmera

A ponte usa apenas as câmeras marcadas para o terminal em Terminais. A principal é configurada em Visão, que também aceita outras. A imagem não é persistida no volume. O fornecedor de IA pode ter políticas próprias de retenção. A webcam do navegador não é acessível pela skill. O pt-BR.json não cita cômodos. Com uma câmera autorizada, é possível dizer “verifique a câmera” sem indicar o cômodo.

## 4 · Rede do Home Assistant

Se o HA estiver no Compose original e o Studio no projeto separado, o hostname studio não será resolvido automaticamente. A forma recomendada é o arquivo compose.ha.yaml, descrito em [INSTALACAO_HA.md](../docs/voice-1.1/INSTALACAO_HA.md#2-rede). Como alternativa temporária, para associar a instância original à rede do Studio, execute na raiz DomusMind, com ambos em execução, no WSL:

```bash
docker network connect domus-studio_default "$(docker compose ps -q homeassistant)"
```

A rede é a padrão criada pelo Compose de studio. Se personalizou nomes, confira docker network ls. Repita após recriar o container do HA ou configure uma rede externa compartilhada nos arquivos Compose. Para desfazer, use docker network disconnect com os mesmos argumentos antes de desligar o Studio. Confie apenas em containers autorizados nessa rede. Se usa outro host, precisa de uma rota protegida até a porta de voz. Não use a porta administrativa. Não há necessidade desta conexão para o botão Estado no HA quando HA_URL já funciona.

## 5 · Ligar a Lambda ao servidor residencial

Para usar o Echo original, a Lambda precisa alcançar a ponte. O exemplo usa domínio próprio gerenciado pela Cloudflare, Cloudflare Tunnel e Access. Se quiser só Home Assistant em rede local, pule as etapas 5 e 6.

1. Escolha um subdomínio exclusivo, por exemplo voz.seudominio.com. Na Cloudflare Zero Trust crie um Service Token chamado domus-lambda. Copie Client ID e Client Secret para um cofre e anote o vencimento.
2. Em Access → Applications crie uma aplicação Self-hosted para o hostname inteiro. Use política **Service Auth** com inclusão somente desse Service Token, sem Bypass nem acesso público. Configure a proteção antes de publicar o hostname.
3. Em Networks → Connectors → Cloudflare Tunnels crie um tunnel gerenciado. Instale cloudflared como serviço no mesmo sistema onde 127.0.0.1:8011 funciona. Siga o comando gerado pelo painel para o seu sistema. Não compartilhe o token de instalação. Em WSL, teste a conectividade e garanta que o serviço inicia com o host.
4. Adicione uma rota de aplicação publicada para o subdomínio com origem HTTP em http://127.0.0.1:8011. A URL externa será https://voz.seudominio.com/voice. Nunca encaminhe para o painel, o backend geral, o banco ou a câmera.
5. Sem credenciais, um POST de teste externo deve ser bloqueado por Access (403 ou redirecionamento de autenticação). Se a ponte receber diretamente e retornar 422, revise a política. Se receber 200, desative a rota até corrigir. A ponte exige ainda Authorization Bearer independente. Desabilite cache para esse host e evite registros de conteúdo.
6. Consulte [Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/get-started/create-remote-tunnel/) e [Service Tokens](https://developers.cloudflare.com/cloudflare-one/access-controls/service-credentials/service-tokens/). Revise custos AWS, domínio e provedores antes de ativar.

## 6 · Criar a skill privada de desenvolvimento

1. Entre no [Alexa Developer Console](https://developer.amazon.com/alexa/console/ask) com a mesma conta Amazon do Echo. Crie uma skill Custom, português Brasil, provisionamento próprio, modelo inicial vazio. Use o nome Central Domus. Copie o Skill ID.
2. Em Build → Interaction Model → JSON Editor cole pt-BR.json. Salve e execute Build Model. O nome de invocação é “central domus”. Se a pronúncia for reconhecida de forma inconsistente, altere o nome na skill, reconstrua e teste. A pergunta livre precisa da expressão inicial “pergunte” ou “me explique”.
3. Na [AWS Lambda](https://console.aws.amazon.com/lambda/) selecione **us-east-1**, crie função Python 3.12 com papel básico de execução e logs. Não crie Function URL. Cole lambda_function.py, defina o handler como lambda_function.handler e faça Deploy. Configure 256 MB, timeout de 7 s, sem VPC para este exemplo. Se usar VPC, garanta saída HTTPS.
4. Adicione o gatilho Alexa Skills Kit com verificação do Skill ID habilitada e preencha o ID exato. Em Configuration → Environment variables cadastre a tabela abaixo. A função não precisa da senha RTSP nem das chaves Gemini. Restrinja quem pode ler os segredos e os logs.
5. Copie o ARN da função. No Developer Console, em Endpoint, selecione AWS Lambda ARN, preencha o padrão e a região North America se exibida. Salve. Em Test ative Development. Não precisa publicar na loja para teste na mesma conta.
6. Diga no Echo físico “Alexa, abrir Central Domus”. A primeira tentativa deve responder que o aparelho ainda não está autorizado. Em Monitor → CloudWatch Logs procure “Dispositivo pendente” na hora exata do teste. Copie o hash de 64 caracteres do Echo para ALLOWED_DEVICES e cadastre-o no Studio em Terminais, tipo “Echo original (skill)”. Use apenas o aparelho verificado. O simulador terá outro hash. Verifique a conta e o idioma pt-BR se a skill não abrir. O hash identifica o aparelho, não a pessoa.
7. Repita a abertura, diga “verifique a câmera”, espere a resposta e diga “resultado” se solicitado. Depois diga “pergunte quanto é sete vezes oito”. Finalize com “sair”. Fora da skill, teste seu comando Sonoff habitual. Se necessário, reabra a skill para pedir o resultado antes de 50 s.

| Variável na Lambda | Valor |
|---|---|
| SKILL_ID | ID que começa com amzn1.ask.skill. |
| ALLOWED_DEVICES | Inicialmente pendente. Depois hash do aparelho. Vários hashes separados por vírgula sem espaços. Cadastre os mesmos em Terminais |
| VOICE_URL | https://voz.seudominio.com/voice |
| VOICE_TOKEN | Mesmo VOICE_TOKEN de studio/.env |
| CF_ID | Client ID do Service Token |
| CF_SECRET | Client Secret do Service Token |

O prazo da Alexa costuma ser cerca de oito segundos e mensagens progressivas não ampliam esse limite. A Lambda usa timeout de socket de 5 s e a ponte devolve estado pendente se necessário. Rede lenta ou inicialização a frio ainda podem causar timeout. A skill não envia retorno espontâneo. “Tem alguém na câmera” é um comando visual. “Pergunte se tem alguém em casa” é texto geral e não abre a câmera.

Referências da Amazon — [Lambda e região](https://developer.amazon.com/en-US/docs/alexa/custom-skills/host-a-custom-skill-as-an-aws-lambda-function.html), [slots](https://developer.amazon.com/en-US/docs/alexa/custom-skills/slot-type-reference.html), [simulador](https://developer.amazon.com/en-US/docs/alexa/devconsole/test-your-skill.html), [prazo de resposta](https://developer.amazon.com/en-US/docs/alexa/custom-skills/send-the-user-a-progressive-response.html).

## 7 · Sonoff e outros dispositivos

Nesta seção, comandos do Compose, .env e cadastro por cômodo referem-se à raiz do projeto original. O Studio tem credenciais próprias em Automação, sem importar automaticamente o token do HA do projeto original.

**Para manter o que já funciona, basta a primeira linha da tabela.** O restante permite que o Home Assistant e o chat do DomusMind também controlem dispositivos selecionados.

| Situação | Como proceder |
|---|---|
| A Alexa já liga os Sonoff | Conserve a integração atual, os nomes e as rotinas. Não exponha novamente os mesmos dispositivos do Home Assistant à Alexa. |
| Sonoff Wi-Fi tradicional no eWeLink | Confira modelo e firmware na lista do [SonoffLAN](https://github.com/AlexxIT/SonoffLAN), integração comunitária. Em Home Assistant Container instale [HACS](https://www.hacs.xyz/docs/use/download/download/) na instância correta, procure SonoffLAN, baixe, reinicie, adicione a integração Sonoff em Dispositivos e serviços e siga a autenticação eWeLink. Comece por um relé de iluminação. Verifique no app se o vínculo com Alexa continuou funcionando. |
| Sonoff Matter | Se já está em um controlador, use o compartilhamento multiadministrador para adicionar ao [Home Assistant Matter](https://www.home-assistant.io/integrations/matter/). A instalação Container exige servidor Matter à parte e rede adequada. Não faça reset para testar. |
| Sonoff Zigbee em hub existente | Procure a integração específica do hub. Um novo pareamento pode remover o dispositivo da rede anterior. Mantenha no hub atual enquanto verifica a compatibilidade. |
| Outros aparelhos | Registre fabricante, modelo, protocolo, cômodo, integração atual, entidade no HA, ações permitidas e teste de retorno de estado. Não assuma suporte universal. |

1. Se ainda não tem Home Assistant, revise o serviço homeassistant no Compose, inclusive o modo privilegiado. Ele usa Container, sem o catálogo de apps do Home Assistant OS. Em rede doméstica confiável, execute docker compose up -d homeassistant e abra http://localhost:8123. Complete o cadastro. Se já tem uma instância, use a existente.
2. Em Configurações → Dispositivos e serviços confirme a entidade, por exemplo switch.luz_escritorio. Em Ferramentas do desenvolvedor → Estados veja o identificador. Em Ações, teste switch.turn_on e switch.turn_off somente numa carga segura, confirme fisicamente e no app. Evite tomadas com equipamentos críticos.
3. Crie um usuário dedicado sem administração, com o mínimo de permissões disponível. No perfil desse usuário, em Segurança, gere um token de longa duração. Trate-o como credencial sensível. Defina HASS_URL=http://homeassistant:8123 para o serviço do mesmo Compose ou a URL interna da instância existente. Defina HASS_TOKEN no .env. Recrie o backend com docker compose up -d backend. Não passe o token do HA à Lambda.
4. No painel ou OpenAPI crie o cômodo e associe POST /api/v1/devices/rooms/{room_id}/devices. Confira o esquema real. Exemplo de campos para um relé que alimenta uma lâmpada — name “Luz escritório”, entity_id “switch.luz_escritorio”, domain “switch”, device_type “light”. Use o domínio da entidade real. O [repositório de cômodos](https://github.com/nielsencastelo/DomusMind/blob/5a41bbc36d0b1f179afce23fc12ea558ec5d2033/backend/app/repositories/room_repo.py) procura a primeira luz do cômodo. Evite ambiguidades.
5. No chat do DomusMind teste “ligue a luz do escritório” e confirme o estado no HA. O [orquestrador](https://github.com/nielsencastelo/DomusMind/blob/5a41bbc36d0b1f179afce23fc12ea558ec5d2033/backend/app/agents/orchestrator.py) atual cobre ligar/desligar iluminação por cômodo. O retorno de sucesso da chamada não comprova fisicamente que o relé mudou. A skill fornecida mantém ações fora do LLM. Portas, alarmes e fechaduras não estão habilitados.
6. Para evoluir, crie uma tabela de nomes autorizados por cômodo e ação. Resolva a entidade antes da chamada, recuse ações fora da lista, use HAService.get_state após a chamada e registre resultado sem segredos. Para uma frase composta como “se tiver alguém, acenda a luz”, primeiro teste uma automação determinística no HA com sensor de presença confiável, temporizador e desligamento. Não autorize acesso físico por inferência de imagem.

## 8 · Satélite do Home Assistant

O [Echo Dot Assist](https://github.com/Gamer92000/echo-dot-assist) substitui o cliente Alexa no aparelho modificado. O projeto indica instalação manual e voz ainda sem validação completa para o Echo Dot 4 Brownie. Não altere o Echo principal. Esta etapa pressupõe um satélite já funcional, ou outro dispositivo Assist que forneça device_id. O pacote não grava firmware.

1. No HA, configure o Assist em português e teste primeiro com o agente do próprio Home Assistant. Para fala local use [Whisper e Piper via Wyoming](https://www.home-assistant.io/voice_control/voice_remote_local_assistant/).
2. Em Dispositivos e serviços, adicione o satélite via ESPHome quando descoberto e selecione o assistente. Veja o [guia do satélite](https://github.com/Gamer92000/echo-dot-assist/wiki/In-Home-Assistant).
3. Instale o agente DomusMind e autorize o terminal conforme [INSTALACAO_HA.md](../docs/voice-1.1/INSTALACAO_HA.md). Ele permite pergunta livre, “e agora?” e esclarecimentos.
4. Se preferir frases fixas, use a alternativa por YAML descrita no mesmo guia.

O que foi reaproveitado do projeto está em [REUSO.md](../docs/voice-1.1/REUSO.md).

## 9 · Reversão

Desative o teste da skill, o gatilho Lambda, o token de serviço e a rota do túnel. Desative os controles de voz no Studio. Remova as automações específicas se necessário. Revalide a iluminação e as rotinas da Alexa. Não redefina dispositivos. Para voltar o Studio à 1.0, siga [ROLLBACK.md](../docs/voice-1.1/ROLLBACK.md).
