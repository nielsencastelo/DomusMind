# Domus: do zero à primeira conversa

O Domus é um assistente que roda no seu computador: conversa por voz, descreve o que a câmera mostra e liga luzes e tomadas.
Reserve uns 20 minutos, quase todos de download.

## Você precisa de

- Windows 10 ou 11, ou Linux, com 8 GB de memória ou mais.
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado e aberto. No Linux, Docker Engine com Compose.
- Chrome ou Edge, microfone e, se quiser, webcam.
- Uma chave do Gemini, criada em <https://aistudio.google.com/apikey>. O uso segue a cota e o preço do Google.

Prefere não usar a nuvem? Use o [Ollama](https://ollama.com) com um modelo que entenda imagens, como `qwen3.5:4b`. Para conversar
por voz sem internet, siga o [guia da IA local](../ia/README.md), em inglês.

## 1. Ligar

1. Baixe o projeto e extraia em uma pasta.
2. No Windows, dê dois cliques em **INICIAR.bat**. Se o Windows avisar que o arquivo é desconhecido, confira se veio da fonte
   certa e escolha **Mais informações → Executar assim mesmo**. No Linux: `bash iniciar.sh`.
3. O painel abre sozinho, já com acesso. No Linux, cole o `ADMIN_TOKEN` do arquivo `studio/.env`.

O idioma fica no canto superior direito e vale para as telas, as respostas e a voz.

## 2. Escolher a IA

Cole a chave do Gemini no aviso que aparece na **Central** e clique em **Testar e usar**. Marque a opção de fotos se quiser que ele
veja a câmera.

## 3. Conversar

Clique em **Conversar por voz**, permita microfone e câmera e espere "Ouvindo". Tente:

- "O que você está vendo?"
- "Por que o céu é azul?"
- "Encerrar conversa"

## 4. Luzes e tomadas (opcional)

1. No PowerShell, na pasta do projeto: `.\INICIAR.bat -Casa`. No Linux: `bash iniciar.sh --casa`. Isso liga também o Home Assistant.
2. Em <http://localhost:8123>, crie uma conta, que fica só no seu computador.
3. **Configurações → Dispositivos e serviços → Adicionar integração**. Escolha a marca. Para Sonoff, entre com a conta do app
   eWeLink. Teste o aparelho ali mesmo.
4. Clique no seu nome → **Segurança → Tokens de acesso de longa duração → Criar token**. Copie. O token do `studio/.env` não serve.
5. No Domus, em **Automação**, cole o token e salve. Clique em **Buscar no Home Assistant**, escolha o aparelho, dê um nome curto e
   o cômodo, e autorize.
6. Em **Assistente**, marque **Permitir ligar e desligar as entidades autorizadas** e salve.

Diga "Ligue a luz do escritório" e depois "Agora desliga". Detalhes em [aparelhos.md](../studio/aparelhos.md), em inglês.

## 5. Alexa (opcional, avançado)

Precisa de um site ou servidor seu. Veja o [guia da Alexa](../alexa/README.md), em inglês.

## Problemas comuns

| Sintoma | O que fazer |
|---|---|
| INICIAR fala em Docker | abra o Docker Desktop, espere ficar pronto e execute de novo |
| "O Google recusou essa chave" | copie a chave inteira, sem espaços |
| "retornou 429" | a cota da chave acabou por enquanto |
| Não sai de "Ouvindo" | escolha outro microfone na lista e confira a permissão do navegador |
| "O Home Assistant recusou o token" | crie o token no Home Assistant, item 4 acima |
| Outro problema | tela **Diagnóstico → Verificar agora** |

## Bom saber

- Com o Gemini, perguntas, áudio e fotos pedidas vão ao Google. O Domus não grava fotos nem áudio em disco.
- Cada pessoa deve usar a própria chave e o próprio computador. Não publique o painel na internet nem compartilhe o `studio/.env`.
- A IA erra. Não use para segurança, saúde ou aparelhos que não possam ser ligados ou desligados por engano.
- Para desligar: na pasta `studio`, `docker compose stop`. Se ligou pelo `RODAR-WSL.ps1`, use no PowerShell, na pasta do projeto, `.\RODAR-WSL.ps1 -Parar`; o banco continua ligado no Docker, e o primeiro comando desliga o banco também.
- Para atualizar, mantenha o `studio/.env`: ele abre suas configurações.
