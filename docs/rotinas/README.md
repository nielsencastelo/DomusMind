# Rotinas: o Domus fica de olho e avisa

Você pede falando, ele salva, e dá para editar na tela **Rotinas**. Vale para câmeras e horários.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim, medições e limites |
| [../studio/cameras.md](../studio/cameras.md) | Ligar câmeras IP, inclusive Yoosee |

| Código | Papel |
|---|---|
| `studio/routines.py` | Modelo da rotina, leitura da fala, horários e acompanhamento das pessoas (`Presence`) |
| `studio/people.py` | Detector de pessoas, no processador |
| `studio/server.py` | `routine_request` (conversa), `look` e `poll` (câmeras), `fire` e `tell` (ações), rotas `/routines`, `/watch`, `/alerts` |
| `studio/web/routines.js`, `tick.js` | Tela, câmeras USB, alarme |
| `studio/test_routines.py`, `tests/bench/routines_real.py`, `bench_people.py` | Testes simulados, conversa com o Gemini real, detector |

## Falar

| Diga | O que acontece |
|---|---|
| "Fica de olho na câmera e, se alguém sair, me chama" | repete o que entendeu, pede um sim e liga a câmera |
| "…se meu pai sair, me chama" | precisa do rosto dele cadastrado; sem isso, oferece vigiar qualquer pessoa |
| "Me avisa se aparecer alguém na cozinha entre dez da noite e seis da manhã" | só aquela câmera, só naquele período |
| "Apaga a luz do escritório todo dia às dez da noite" | salva na hora |
| "Me lembra de tomar o remédio amanhã às oito" | fala o lembrete uma vez |
| "Muda para onze e meia", "pausa essa rotina", "apaga essa rotina" | edita, pausa ou apaga; apagar pede um sim |
| "Quais são as minhas rotinas?" | lista e abre a tela |

## Várias câmeras

- Em **Rotinas → Câmeras deste computador → Mostrar câmeras**, marque até quatro câmeras USB e dê nome a cada uma.
- As câmeras IP cadastradas em **Visão** entram sozinhas.
- O Domus junta o que todas veem: ir da sala para a cozinha não é sair.
- Ele olha com mais frequência onde há gente. O aviso diz em qual câmera a pessoa foi vista por último.

## O aviso

Ele chama em voz alta e na tela a cada 12 segundos, por até 5 minutos, até alguém clicar em **Estou indo**.
Para o celular: instale o aplicativo do Home Assistant, entre na conta e escolha o aparelho em **Aviso no celular**.

## Limites

- **É uma ajuda, não um equipamento de segurança nem de saúde.** Câmera, rede ou navegador podem falhar.
- Ele não sabe quem é idoso só de olhar. Reconhece quem autorizou o cadastro do rosto.
- Câmera USB depende da aba aberta. Câmera IP, não.
- Peça a autorização de quem vai ser visto. As imagens são analisadas neste computador e descartadas: só a última de cada câmera fica na memória.
- Para entender o pedido, a **fala** vai ao modelo escolhido, como no resto da conversa.

**Situação (26/12/2026):** 🟢 testes simulados, tela no Chrome com duas webcams falsas e 10 de 10 conversas com o Gemini real.
🔴 Falta testar com pessoas e câmeras de verdade, e o aviso em um celular.
