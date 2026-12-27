# Câmeras IP, inclusive Yoosee

O Domus lê câmeras por **RTSP**, direto na rede da casa. As imagens não passam pelo site do fabricante.

## Ver ao vivo

Em **Central**, cada câmera tem a sua aba. Clique nela, e a imagem aparece ao vivo, cerca de 8 quadros por segundo, e o Domus
responde pelo que ela mostra. **Capturar quadro** congela; **Fechar imagem** solta a câmera. 🟢 Testado com uma Hikvision DS-2CD3125G0-IS: 1,2 s até a primeira imagem.

**Todas juntas:** em **Central**, seção **Câmeras da casa**, clique em **Ver todas ao vivo**. Clique em uma imagem para ampliar. **Parar imagens** desliga.

**Pela fala:** "olha o quintal", "tem alguém na sala?". Sem dizer onde ("cadê o cachorro?"), ele procura em todas. O nome e o **cômodo** cadastrados são o que ele
reconhece: preencha os dois.

## Yoosee

1. No aplicativo Yoosee, abra as configurações da câmera e ative **RTSP** ou **conexão NVR**. Crie uma senha ali. O nome muda conforme o modelo.
2. Veja o **IP** nas informações do aparelho ou no roteador. Peça ao roteador para manter esse IP.
3. No Domus, em **Visão**, cadastre a câmera com o tipo **Yoosee**, IP, porta 554, usuário `admin` e a senha criada.
4. Capture uma imagem. Se vier, ela já serve para perguntas e rotinas.

| Se não vier imagem | Tente |
|---|---|
| Não há opção de RTSP ou NVR no aplicativo | atualize a câmera; alguns modelos, sobretudo a bateria, não oferecem |
| Senha recusada | é a senha de RTSP/NVR, não a da conta do aplicativo |
| Continua sem imagem | troque o caminho para `/onvif1`, a imagem maior |
| "A câmera não responde na rede" | o computador precisa estar na mesma rede da câmera; veja abaixo |
| "Está ligada, mas não mandou imagem" | ela atende uma conexão por vez: feche outro programa ou gravador que a use |

O padrão é `/onvif2`, a imagem menor. Usuário, porta e caminhos vêm de relatos da comunidade, não do fabricante:
[Home Assistant](https://community.home-assistant.io/t/trying-to-get-ip-camera-to-work-yoosee/32842) e
[iSpy](https://www.ispyconnect.com/camera/yoosee).

**Câmera atrás de outro roteador.** Um roteador extra ou mesh pode criar uma rede própria. Compare os três primeiros números do IP da câmera com os do
computador: se forem diferentes, um não enxerga o outro. Duas saídas:

- ligar também o Wi-Fi do computador na rede das câmeras, mantendo o cabo. Confira se o Wi-Fi não está desligado no Windows; ou
- pôr o roteador extra em modo **Ponto de acesso** (AP). Tudo fica em uma rede só, e os IPs das câmeras mudam.

🟢 Testado com duas Yoosee reais, programa 37.0.14, com o Domus no WSL (27/12/2026). A primeira imagem leva de 3 a 6 segundos.

⚠ Nessas câmeras, com a conexão NVR ligada, **quem estiver na mesma rede vê o vídeo sem senha**. Não deixe visitas nessa rede: use a rede de convidados do roteador.
O Domus só vê a imagem: não gira a câmera nem usa o áudio dela.

## Outras marcas

Hikvision usa o tipo **Hikvision ou RTSP** sem caminho. Para outra marca, preencha o **Caminho RTSP** do manual.
Para caminhos que começam com `/onvif`, o Domus tenta a ponte (`yoosee.py`), depois UDP e TCP; nos demais, só TCP (`server.py:views`).
