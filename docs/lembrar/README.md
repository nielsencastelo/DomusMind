# Lembrar: memória e histórico no Studio

O que a pessoa pediu para guardar, o que aconteceu na casa e, se ligado, as conversas de outros dias. Sem banco nem serviço a mais.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim, medições e limites |

| Código | Papel |
|---|---|
| `studio/recall.py` | Arquivo cifrado, regras, leitura da fala e textos que vão ao modelo |
| `studio/server.py` | `memory_request`, `past_note`, rotas `/memory` |
| `studio/web/memory.js` | Tela **Memória** |
| `studio/test_recall.py`, `tests/bench/recall_real.py` | Testes simulados e com o Gemini real |

## Falar

| Diga | Resultado |
|---|---|
| "Lembra que eu gosto da luz bem fraca à noite" | guarda |
| "Minha comida favorita é lasanha" | pergunta se deve guardar; "sim" guarda |
| "Não gosto mais de café com açúcar" | corrige a memória antiga |
| "Esquece aquela informação da chave" | apaga |
| "Não guarde esta conversa" | apaga e para de guardar esta conversa |
| "O que aconteceu ontem?", "quando alguém apareceu na sala?" | responde pelo registro e diz quando a câmera não vigiava |
| "O que a gente conversou ontem?" | só com **Guardar também as conversas** ligado na tela |

## De quem é cada memória

- Se o Domus reconhece quem fala, por rosto ou voz, o que é da pessoa fica no nome dela e só entra na conversa quando ela é reconhecida.
- Sem reconhecer, a memória vale para a casa.
- **Quem abre o painel vê todas** na tela Memória. É uma separação de conversa, não um cofre entre moradores.

## O que fica guardado

`recall.bin`, cifrado com a `STORAGE_KEY`, no mesmo volume de `settings.bin`. Sem imagens nem áudio.

| Dado | Padrão | Prazo |
|---|---|---|
| Memórias pedidas | sim | até apagar |
| Visitas nas câmeras, avisos e aparelhos ligados pelo Domus | sim | 7 dias; pode ser 30, 90 ou nada |
| Conversas | **não** | o mesmo prazo |

- As câmeras só registram enquanto uma [rotina](../rotinas/README.md) está vigiando. Contam pessoas, não animais nem entregas.
- Com o Gemini, as memórias e o trecho do registro que ajudam na pergunta vão ao Google junto com ela. No modo local, nada sai.

**Situação (26/12/2026):** 🟢 testes simulados, tela no Chrome e 12 de 12 conversas com o Gemini real. 🔴 Falta uso com moradores e câmeras reais.
