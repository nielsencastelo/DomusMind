# Decisões

## 25/12/2026 · Vocabulário da casa na transcrição

Fala sintética do Windows em português, faster-whisper `int8_float16`, RTX A2000 12 GB, 48 transcrições após 3 de aquecimento.
Repetir: `python tests/bench/bench_voice.py medium`.

| Modelo | Áudio | Comandos certos, antes → depois | Mediana | p95 |
|---|---|---|---|---|
| `small` | limpo | 16 → **24** de 24 | 171 → 162 ms | 205 → 183 ms |
| `small` | com ruído | 4 → **21** de 24 | | |
| `medium` | limpo | 17 → **24** de 24 | 351 → 352 ms | 389 → 394 ms |
| `medium` | com ruído | 3 → **24** de 24 | | |

Frases sem nomes da casa: 5 de 6 nos dois casos, ou seja, não piorou. Silêncio, chiado, zumbido e cliques: sempre texto vazio.
Os tempos valem para os dois tipos de áudio juntos. 🔴 Não mede voz humana, sotaque nem microfone.

## 25/12/2026 · Voz e visão juntas na mesma placa

`python tests/bench/bench_gpu.py`: whisper `medium` e `gemma4:e4b` no Ollama, 15 s por fase, 3 aquecimentos, imagem fixa. Memória do computador inteiro.

| Fase | Voz, mediana / p95 | Visão, mediana / p95 | Pico de VRAM | RAM |
|---|---|---|---|---|
| Parado, antes | — | — | 1,1 GB | 25,8 GB |
| Só voz | 379 / 398 ms | — | 6,6 GB | 26,4 GB |
| Só visão | — | 342 / 358 ms | 6,4 GB | 26,4 GB |
| Juntas | 849 / 912 ms | 538 / 604 ms | **6,5 GB de 12** | 26,4 GB |

Sem erros. Os dois modelos ficam carregados em todas as fases. Não inclui captura da câmera, síntese de voz nem o XTTS, que também usa a GPU.
A imagem fixa favorece o cache do Ollama.

## 25/12/2026 · Avaliado

| Assunto | Resultado |
|---|---|
| Caminho local com [Wyoming](https://www.home-assistant.io/integrations/wyoming/) | O componente do Home Assistant já recebe texto do Assist. Whisper e Piper entram pelo pipeline do Assist, sem código aqui. 🔴 Falta testar com um aparelho |
| Segundo agente em consultas ambíguas | Não adotado. Pedir o cômodo ou o período por regra resolve, sem outra chamada ao modelo |
| Atalhos locais | Adotados para luzes |
| Identificação de quem fala | Não implementada. Exigiria consentimento, perfil apagável e "não sei quem é", e mesmo assim não poderia liberar nada |

## Falta testar com aparelhos

O roteiro está em [testes](../implementacao/testes.md#testes-físicos-pendentes).
