# Decisões

## 26/12/2026 · Rotinas por voz, várias câmeras e vários microfones

Origem: pedido do usuário. "Fica de olho na câmera e, se um idoso ou meu pai sair, me chame", tudo falando e editável.

| Decisão | Por quê |
|---|---|
| O modelo só transforma a fala em uma rotina de formato fixo; quem vigia e executa é o servidor | Não depende do modelo nem gasta chamadas enquanto vigia |
| Detector YOLOX-S no processador, Apache-2.0 | Sem custo por imagem, e a placa fica livre |
| Rosto dá o nome, corpo mantém o acompanhamento | A pessoa vira de costas |
| 20 segundos sem ver antes de avisar, ajustável de 5 a 600 | Evita alarme por um passo fora do quadro |
| Câmera USB pelo navegador, com relógio em `Worker` | O WSL não acessa a webcam, e a aba escondida atrasa os relógios |
| Celular pelo Home Assistant | Já é a ponte da casa; não cria outra conta |
| Todos os campos do formato são obrigatórios | Com `start` e `end` opcionais, "entre dez da noite e seis da manhã" sumia em 4 de 6 tentativas; depois, 24 de 24 certas |
| O modelo não diz que apagou ou mudou rotina | Disse "Rotina apagada" sem apagar |
| O formato não usa opção vazia | O Gemini respondia erro 400 e só o teste com o modelo real mostrou |

**Medições:** pessoas achadas em 240 de 240 cenas montadas com fotos públicas, nenhuma em 20 imagens de ruído, cerca de 100 ms por imagem.
Conversas com o Gemini real e casa simulada: 10 de 10. Leitura do pedido em cerca de 1 segundo.
🟡 Cenas montadas são mais fáceis que uma sala real, escura ou com móveis na frente.

**Microfones:** ver [../studio/conversa.md](../studio/conversa.md). **Yoosee:** ver [../studio/cameras.md](../studio/cameras.md).
