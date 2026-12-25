# Rostos: cadastro e identificação

O Domus cadastra o rosto de quem autoriza e reconhece a pessoa nas imagens do painel do Studio. Tudo roda neste computador.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim, medições e pendências |
| [../implementacao/contrato.md](../implementacao/contrato.md) | Rotas, erros e limites |

| Código | Papel |
|---|---|
| `studio/faces.py` | Motor (YuNet e SFace), cadastro cifrado, frases e respostas |
| `studio/server.py` | Rotas `/faces…`; `panel_face`, `who_speaks` e `name_allowed` no `/ask` |
| `studio/test_faces.py` | Testes com motor simulado, em `tests/run_wsl.sh` |
| `tests/bench/bench_faces.py`, `faces_real.py` | Medição com os modelos reais e a base LFW |

**Situação (25/12/2026):** servidor pronto. 🔴 Falta a tela, com o Codex (CX7), a construção no Docker e o teste com pessoas na webcam.

**Modelos:** o Docker baixa na construção. Fora dele, rode `python faces.py` em `studio/`: baixa 39 MB para `studio/.modelos`
(ou `DM_FACES`) e confere o SHA-256.

**Dados:** `faces.bin`, no mesmo volume de `settings.bin` e com a mesma `STORAGE_KEY`. Guarda nome, assinaturas e datas; nunca fotos.
Para reverter, volte a versão: a 1.1.0 ignora esse arquivo. Apague os rostos antes, se não quiser mantê-los.
