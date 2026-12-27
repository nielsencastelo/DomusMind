# Conversar por voz no painel

O Domus ouve pelo microfone, vê pela webcam ou por uma câmera de rede e responde falando, sem Alexa. Usa a API do Gemini.

## Antes, uma única vez

1. Docker Desktop aberto. Execute `./INICIAR.ps1` e entre com o `ADMIN_TOKEN` de `studio/.env`.
2. Em **Assistente**: escolha Gemini em Texto, em Visão e em Voz do painel; preencha a chave; marque **Permitir envio do quadro
   ao Gemini**; deixe o **Modo local estrito** desmarcado. Salve.

## Roteiro de apresentação

1. Feche Teams, Zoom e OBS, que podem prender a câmera. Use Chrome ou Edge em <http://localhost:8787>.
2. Em **Central**, clique em **Conversar por voz** e permita câmera e microfone.
3. Confira a webcam e o microfone nas duas listas. A barra ao lado do botão mexe quando você fala.
4. Espere "Ouvindo… pode falar". Fale e faça uma pausa: um segundo de silêncio encerra a sua vez.

| Diga | Mostra |
|---|---|
| "O que você está vendo?" | visão |
| Mostre um objeto: "O que eu tenho na mão?" | foto nova a cada pergunta |
| "E de que cor é?" | memória da conversa |
| "Quem está falando?" | [reconhecimento de voz](../vozes/README.md), se estiver ligado |
| "Por que o céu é azul?" | pergunta geral, sem falar da imagem |
| "Encerrar conversa" | sai e desliga o microfone |

## Interromper, trocar de tela e escolher a câmera

- **Interromper:** fale por cima ("para de falar", ou já a próxima pergunta), clique em **Parar de falar** ou aperte Esc.
- **Outras telas:** a conversa continua, com um aviso fixo no canto para voltar ou encerrar.
- **Câmera:** a conversa vê pela aba escolhida, a de uma câmera de rede ou **Webcam · USB**. Quem nunca escolheu usa a webcam.
  "Olha o quintal" usa a câmera citada, e "cadê o cachorro?" procura em todas; se for demorar, ele avisa. As imagens usadas aparecem na resposta.
- **Quem manda:** com a sua voz cadastrada, só ela dá ordens. [Como funciona](../vozes/README.md).

## Fale do seu jeito

Não há frase certa: "dá uma claridade aqui", "agora desliga a outra", "apaga tudo", "quem está do meu lado?", "e a roupa dela?". Um pedido e uma pergunta
podem vir juntos: "liga a luz e me diz as notícias". Portão, bomba e aquecedor pedem confirmação. Para depois ou para sempre, peça uma [rotina](../rotinas/README.md): "apaga a luz todo dia às 22h".

**Vários microfones:** em **Microfones da casa**, marque os que devem ouvir e diga onde ficam, como `Escritório`. Todos ouvem juntos, e vale o que captou
melhor em relação ao próprio ruído. "Liga a luz" acende a do cômodo de onde você falou, se houver uma só. São até seis, ligados a este computador;
todos desligam ao encerrar a conversa.

## Sem internet

Em **Assistente → Onde o Domus pensa**, escolha **Tudo neste computador**. Instalação e diferenças: [as IAs do projeto](../ia/README.md).

## Idiomas

Fale em português, inglês ou espanhol: ele responde no mesmo idioma. "Responda em inglês" fixa o idioma da conversa; "fale em português" desfaz.

## Internet

Em **Assistente → Privacidade e permissões**, marque **Permitir consultar a internet**. Depois peça: "consulte o site exemplo.com.br" ou "quais as
notícias de hoje?". As fontes aparecem abaixo da resposta. A pergunta vai ao Google, e a busca pode ter custo.

## Saída de som

Em **Central**, clique em **Testar som**: três notas tocam e aparece a lista de saídas. A escolha fica salva no navegador.

- Vale para a voz do Gemini e para o teste. A voz do navegador sai sempre pela saída padrão do Windows.
- Se a saída escolhida sumir, o painel usa a padrão e avisa.
- Escolher a saída exige Chrome ou Edge.

## Problemas

| Sintoma | O que fazer |
|---|---|
| Não sai de "Ouvindo" | outro microfone na lista; permissão no cadeado do navegador |
| Entende errado ou responde sozinho | aproxime o microfone; abaixe o volume das caixas; reduza o ruído da sala |
| Voz robótica | a voz do Gemini falhou e entrou a do navegador; o aviso diz o motivo |
| "Modo local estrito" | desmarque em **Assistente** |
| Erro 429 | cota da chave Gemini; espere ou use outra chave |
| Sem internet | não funciona; em **Assistente**, volte Texto e Visão para Ollama e use o teclado |

## Privacidade e custo

- A cada pergunta, a gravação vai ao Google. Se a câmera estiver marcada, vai também uma foto da que estiver ativa. O painel não grava nada em disco.
- Avise quem estiver na sala. O uso é cobrado ou descontado da cota da chave.
- Nada é enviado enquanto ninguém fala.
