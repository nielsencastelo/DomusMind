# DomusMind Studio 1.1 · Precision 5860

Versão de teste para Windows 11, Docker Desktop com WSL2 e Ollama. Base conferida em [nielsencastelo/DomusMind · 5a41bbc](https://github.com/nielsencastelo/DomusMind/tree/5a41bbc36d0b1f179afce23fc12ea558ec5d2033). O ZIP contém o projeto base completo com o novo módulo. Não inclui chaves, credenciais pessoais, banco de dados, pesos de modelos ou firmware.

## O que você quer fazer

| Situação | Vá para |
|---|---|
| Nunca usei | [Guia de uso](docs/guia/pt-BR.md) · [English](docs/guia/en.md) · [Español](docs/guia/es.md) |
| Instalação com todos os detalhes | [Primeiro teste em cinco etapas](#primeiro-teste-em-cinco-etapas) |
| Já uso a 1.0 | [Atualizar da 1.0](#atualizar-da-10) |
| Voltar para a 1.0 | [Reversão](docs/voice-1.1/ROLLBACK.md) |
| Home Assistant e satélites | [Instalação no Home Assistant](docs/voice-1.1/INSTALACAO_HA.md) |
| Conversar por voz no painel, com o Gemini | [Conversa e roteiro de apresentação](docs/studio/conversa.md) |
| Ligar luzes e tomadas, inclusive Sonoff | [Aparelhos](docs/studio/aparelhos.md) |
| Configurar e usar a Alexa | [Guia da Alexa](docs/alexa/README.md), ou a tela Ajuda do painel |
| Alexa por AWS Lambda, e Sonoff | [Alexa](docs/voice-1.1/ALEXA.md) |
| O que foi testado e o que falta | [Validação](docs/voice-1.1/VALIDACAO.md) |

| Porta | Uso | Acesso padrão |
|---|---|---|
| 8787 | painel | só esta máquina |
| 8011 | ponte de voz, só texto | só esta máquina |
| 11434 | Ollama, no Windows | já existente |
| 8000 e 8123 | backend original e Home Assistant, opcionais | já existentes |

![Studio 1.1 com câmera simulada](studio/painel.png)

## Primeiro teste em cinco etapas

1. Extraia o ZIP em uma pasta nova. Abra o Docker Desktop em Linux containers. Não é preciso habilitar a GPU no container do Studio. O Ollama roda no host, onde usa a GPU quando disponível.
2. No Windows, dê dois cliques em `INICIAR.bat`, ou execute `./INICIAR.ps1` no PowerShell. O painel abre já autenticado. No WSL, execute `bash iniciar.sh`. Escolha apenas um método. Se a política do PowerShell bloquear o script, execute os comandos manuais abaixo. Se o protótipo anterior estiver escutando na porta 8011, pare apenas aquele serviço antes de iniciar o novo.
3. Abra [localhost:8787](http://localhost:8787). No editor local, abra studio/.env e copie apenas o valor ADMIN_TOKEN para o login. Não envie o arquivo ou fotos dele. Cada visita exige novo login. O navegador mantém o token em memória.
4. Se o modelo inicial, `gemma3:4b`, não estiver instalado, a Central mostra os instalados que aceitam imagem. Escolha um e clique em Usar este modelo. Para trocar depois, use Assistente. Em Central, teste primeiro uma pergunta geral. Para a câmera, comece pela webcam USB.
5. Após validar o painel, siga [Voz e automação](studio/VOZ.md) para o Echo e os Sonoff. Não é necessário modificar ou restaurar o Echo.

### Comandos manuais no PowerShell

Execute a partir da pasta que contém este guia.

```powershell
Set-Location studio
py -3 setup_studio.py
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://localhost:8787/health
```

No WSL, use python3 no lugar de py -3 e curl -fsS para health. Se não houver Python no host, gere o .env a partir de studio no PowerShell com `docker run --rm -v "${PWD}:/work" -w /work python:3.11-slim python setup_studio.py`. Depois rode o Compose da pasta studio. Não execute docker compose da raiz para este teste. O projeto principal tem mais serviços, exige configuração própria e pode executar migrações.

### Atualizar da 1.0

1. Guarde uma cópia de `studio/.env` e do volume, como em [ROLLBACK.md](docs/voice-1.1/ROLLBACK.md#antes-de-atualizar).
2. Extraia a 1.1 em uma pasta nova. Copie o `studio/.env` da 1.0 para a pasta `studio` nova. Não gere outro.
3. Na pasta `studio` nova, execute `docker compose up -d --build`. O volume é o mesmo da 1.0.
4. Entre com o mesmo `ADMIN_TOKEN`. Chaves, câmera e permissões continuam. A configuração anterior fica em `settings.v1.bak`.
5. Cadastre o Echo em Terminais. Antes do cadastro, só há perguntas locais na skill. Vincule uma câmera e autorize visão por terminal. O `.env` antigo não tem `ASSIST_TOKEN`; ele é opcional.

Se o serviço não iniciar e o log citar `STORAGE_KEY`, o `.env` não é o original. Nada foi alterado: restaure o arquivo certo.

### Se você já tem o repositório do DomusMind, sem o Studio

Faça backup das configurações, PostgreSQL e volumes. Confirme o estado do Git. Use uma branch dedicada. Exemplo no WSL, alterando o caminho do pacote.

```bash
git status --short
git switch -c feature/domusmind-studio
PACOTE=/caminho/extraido/DomusMind
test ! -e studio && cp -R "$PACOTE/studio" ./
cp -n "$PACOTE"/{INICIAR.ps1,iniciar.sh,LEIA_PRIMEIRO.md} .
git check-ignore studio/.env
bash iniciar.sh
```

Copie de uma extração limpa, antes de gerar credenciais. Se studio já existir, revise as diferenças e preserve o .env e a chave de armazenamento. Não mescle às cegas. O pacote mantém backend, docker-compose.yml da raiz e esquema de dados originais. Na 1.0, a única alteração em arquivo original era um link em frontend/src/components/app-shell.tsx no menu lateral desktop. A 1.1 também altera arquivos em `backend/app`, listados em [HANDOFF.md](docs/voice-1.1/HANDOFF.md). Eles são necessários para o modo “DomusMind · somente consulta”. Compare e adicione apenas o link se desejar. O endereço localhost pressupõe que o navegador está no Precision. O Studio funciona sem esse link.

## Configuração da IA

- **Ollama local**. Em Assistente, use Listar Ollama e escolha um modelo instalado; a lista indica os que aceitam imagem. Texto e visão podem usar modelos diferentes. O padrão é `gemma3:4b`; se quiser usá-lo, execute antes `ollama pull gemma3:4b`. As medições desta máquina estão em [VALIDACAO.md](docs/voice-1.1/VALIDACAO.md#medições). O Studio não baixa modelos automaticamente. Evite modelos marcados como cloud se quiser dados locais. Confirme uso real da GPU com ollama ps e nvidia-smi. Comece sem executar simultaneamente YOLO, Whisper, XTTS e outros LLMs.
- **Gemini**. Crie ou reutilize uma [chave de API](https://aistudio.google.com/apikey) sem compartilhá-la. Cole em Assistente → Chave da API Gemini. Salve antes de clicar em Listar Gemini. Selecione o identificador de um modelo ativo que aceite texto e imagem. O valor inicial é apenas exemplo, sujeito a descontinuação. A lista retorna até 100 modelos generateContent e não prova suporte visual. Primeiro mude Texto para Gemini. Pergunte “Qual é a capital do Rio Grande do Norte?”. Se quiser analisar uma foto na nuvem, selecione Gemini em Visão e marque a permissão de imagem. Salve. Há custos e cotas conforme a conta.
- **Híbrido recomendado**. Texto Gemini, Visão Ollama. Não há tentativa automática em outro provedor quando ocorre erro. O modo local estrito restringe os destinos HTTP do Studio e recusa modelos remotos identificados pelo Ollama. Para garantir isolamento, controle também a saída de rede dos serviços locais. A skill da Alexa e o ditado do navegador continuam usando a rede. A chave, credenciais e configuração ficam cifradas no volume studio_data. STORAGE_KEY fica em studio/.env. Guarde backups separados. O administrador do host pode acessar os dois. Não remova o .env para resolver falhas. Campos secretos vazios mantêm o valor. Digite __DELETE__ para excluir um segredo.
- **Estilo**. Ajuste a personalidade para “Você é Domus, meu assistente residencial. Responda em português, cite apenas o que consegue observar e peça confirmação quando faltar contexto.” A memória guarda até quatro trocas por conversa, em RAM; o número é ajustável. Fotos não entram nessa memória. Salvar a configuração, reiniciar ou limpar remove esse contexto. Resultados de voz têm expiração própria. Pessoas que compartilham um Echo compartilham também aquele contexto.

## Testar as duas câmeras

### EMEET USB

Use Chrome ou Edge no Windows da própria workstation em localhost. Em Central → Webcam · USB, ative a webcam, conceda acesso e selecione a EMEET. Feche Teams ou Zoom se o dispositivo estiver ocupado. A prévia fica no navegador. Capture um quadro, confira a imagem e clique em Descrever cena ou Há alguém?. Faça perguntas sobre o quadro. Para atualizar, ative e capture de novo. A imagem só vai à ponte quando você pede análise. A webcam usada é a do computador que abriu a página. Não requer USB no WSL nem driver no container. Fechar imagem remove o quadro exibido e interrompe a prévia.

### Hikvision IP

A foto identifica a marca. IP, canal e modelo exatos precisam ser verificados no roteador, no NVR ou no painel do equipamento. O IP 192.168.2.218 do repositório é um valor de exemplo, não confirmação do IP atual.

1. Reserve o IP privado via DHCP, crie usuário de visualização e confirme RTSP no dispositivo. Comece com H.264 no substream. Mantenha o dispositivo fora da internet.
2. Valide com VLC → Abrir fluxo de rede. Padrão implementado para canal 1 — rtsp://IP:554/Streaming/Channels/102 para secundário, 101 para principal. O caminho real depende do modelo. Use o diálogo de autenticação. Se o equipamento usar outro caminho, informe-o em Visão → Caminho RTSP.
3. Em Visão preencha apenas o IP sem protocolo, porta RTSP, canal, fluxo, usuário e senha. Salve e feche. Capture um quadro. O programa lê uma imagem por pedido e libera a conexão. Falha na captura não consulta outra câmera.
4. Confira fisicamente o ambiente antes de liberar a voz. Pergunte “Há uma cadeira visível? Em qual lado?”. Troque algo no ambiente, capture novamente e compare. Para evitar confusão, o horário ao lado da foto indica quando o navegador recebeu o quadro. Não é o relógio interno da câmera.
5. A consulta da skill faz nova captura RTSP. Não usa a EMEET nem o quadro anterior do navegador. Cada terminal só consulta as câmeras marcadas para ele em Terminais. Se o cômodo citado não tiver câmera, o Domus avisa e não usa outra. Não use análise por IA como garantia de segurança ou para abrir o portão.

## Integrações e limites

- **DomusMind original**. Com o backend já ativo em 8000, use Diagnóstico → Verificar agora. “DomusMind · somente consulta” nunca aciona dispositivos nem câmeras do backend. Em “DomusMind · agentes e ações”, o painel encaminha o texto ao POST /api/v1/chat com sessão própria. Esse modo pode executar os fluxos existentes de dispositivos, memória, provedores e câmera, mediante confirmação no painel. Não herda os bloqueios, credenciais ou a seleção visual do Studio. O botão Limpar troca a sessão, não apaga o banco original. Não use esse modo para fotos privadas sem revisar a configuração original. Na 1.1, uma câmera inexistente ou ambígua gera erro, sem cair na padrão.
- **Home Assistant**. Em Automação, configure o token e a entidade exata, como switch.luz_escritorio. O botão Estado no HA consulta somente essa entidade. Ligar e desligar por voz vem desativado e exige permissão geral, do terminal e da entidade. Conserve os Sonoff no caminho original da Alexa.
- **Ditado e leitura**. O botão Ditar usa reconhecimento disponível no navegador e pede confirmação, pois pode enviar áudio ao fornecedor. Não há escuta permanente. Leitura usa a síntese do navegador. Não confundir com os serviços Whisper e XTTS do backend original.
- **Rede**. As portas 8787 e 8011 são mapeadas em loopback. Se Gemini funcionar e Ollama não, confira se o Ollama aceita tráfego da rede Docker e revise OLLAMA_URL no studio/.env. DOMUS_URL e HA_URL também são configuráveis. Use rota interna e firewall. Evite expor Ollama, RTSP, Home Assistant, o painel ou o backend na internet. A instalação padrão assume Docker Desktop. Se alterar URLs, rode docker compose up -d --force-recreate na pasta studio.
- **Diagnóstico**. Comece pela tela Diagnóstico, que indica a correção de cada falha. Em studio execute docker compose ps e docker compose logs --tail 60 studio. Em caso de falha de imagem, confira porta, canal, credencial de vídeo, resolução e conectividade a partir do container. Antes de compartilhar logs, remova URLs, senhas e chaves.
- **Testes**. Em studio execute `docker compose run --rm studio python -B test_studio.py` ou instale requirements.txt em ambiente Python 3.11/3.12 isolado e execute python -B test_studio.py. Os testes substituem serviços externos e usam pasta temporária. Não usam a câmera física. A suíte completa roda no WSL com `bash tests/run_wsl.sh`; veja como criar os ambientes em [VALIDACAO.md](docs/voice-1.1/VALIDACAO.md#ambientes-de-teste).
- **Reversão**. Para voltar à 1.0, siga [ROLLBACK.md](docs/voice-1.1/ROLLBACK.md). Para desligar, em studio execute docker compose down sem -v. Preserve studio/.env e o volume. Remova o link opcional do frontend. Se ativou integração externa, revogue as credenciais e desative o túnel e o gatilho da skill.

### Referências

[DomusMind](https://github.com/nielsencastelo/DomusMind) · [Visão Gemini](https://ai.google.dev/gemini-api/docs/image-understanding) · [Visão Ollama](https://docs.ollama.com/capabilities/vision) · [Webcam](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia) · [Echo Dot Assist](https://github.com/Gamer92000/echo-dot-assist).
