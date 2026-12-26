# Vozes: cadastro e reconhecimento de quem fala

O Domus aprende a voz de quem autoriza e trata a pessoa pelo nome na conversa do Studio. **Experimental.** O reconhecimento roda neste computador.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim, medições e pendências |
| [../implementacao/contrato.md](../implementacao/contrato.md) | Rotas e erros |

| Código | Papel |
|---|---|
| `studio/speakers.py` | Motor, limites, frases e respostas. Reusa o cadastro de `faces.py` |
| `studio/server.py` | Rotas `/speakers…`; `who_talks` no `/listen`; `panel_voice` e `by_voice` no `/ask` |
| `studio/web/speakers.js` | Tela **Vozes**, em Assistente |
| `studio/test_speakers.py` | Testes com motor simulado |
| `tests/bench/bench_speakers.py`, `bench_short.py`, `speakers_real.py` | Medição com o modelo real e fala pública em português |

**Situação (25/12/2026):** servidor e tela prontos. 🔴 Faltam a construção no Docker e o teste com pessoas ao microfone.

## Usar

1. Em **Assistente → Vozes**, ligue **Reconhecer vozes localmente**.
2. **Cadastrar voz**: escreva o nome, autorize e leia três frases. Ou diga "cadastre minha voz", que só abre a tela.
3. **Testar minha voz** confere sem usar a internet.
4. Na conversa por voz, pergunte "quem está falando?" ou "quem sou eu?".

- Fale pelo menos um segundo e meio. Em perguntas mais curtas ele pede uma frase maior.
- A conversa por voz já envia o áudio ao Google para transcrever, e isso não mudou. O cadastro e o reconhecimento não enviam nada.
- O nome só vai ao Gemini com a autorização própria desta tela.
- **Obedecer só às vozes cadastradas** (ligado): os outros podem conversar, mas não usam aparelhos, câmeras, internet, rotinas nem memória. O que é digitado no painel continua valendo.
- Funciona só no painel. Alexa e Assist não reconhecem quem fala.

**Modelo:** o Docker baixa na construção. Fora dele, `pip install -r requirements.txt` e `python speakers.py` em `studio/`: 28 MB, com SHA-256 conferido.

**Dados:** `speakers.bin`, no mesmo volume de `settings.bin` e com a mesma `STORAGE_KEY`. Guarda nome, assinaturas e datas; nunca gravações.
Versões anteriores ignoram esse arquivo. Apague as vozes antes de voltar a versão, se não quiser mantê-las.
