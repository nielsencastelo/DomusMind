# As IAs do DomusMind

**Uma ouve. Uma vê. Uma reconhece você. Uma responde. E você escolhe onde elas pensam: na nuvem ou só no seu computador.**

| Quem | O que faz por você | Onde roda | Modo local |
|---|---|---|:---:|
| 🧠 **Qwen 3.5** ou **Gemma**, pelo Ollama | Conversa, entende "dá uma claridade aqui" e descreve a câmera | seu computador | ✅ |
| ✨ **Gemini Flash** | Conversa e visão mais precisas, e pesquisa no Google | Google | — |
| 👂 **Whisper small** | Transforma a sua fala em texto | seu computador | ✅ |
| 🗣️ **Kokoro** | Fala em português, inglês e espanhol, com voz feminina | seu computador | ✅ |
| ✍️ **Gemini Transcribe 1** | Transforma a sua fala em texto, conhecendo os nomes da casa | Google | — |
| 🎙️ **Gemini TTS, voz Kore** | A voz mais natural | Google | — |
| 🙂 **YuNet + SFace** | Cumprimenta pelo nome quem autorizou o rosto | seu computador | ✅ |
| 🚶 **YOLOX-S** | Vê se há pessoas na câmera, para as [rotinas](../rotinas/README.md) | seu computador | ✅ |
| 🔊 **CAM++** | Percebe quem está falando | seu computador | ✅ |
| 🧭 **MiniLM multilíngue** | Acha na [memória](../lembrar/README.md) o que tem o mesmo sentido, mesmo com outras palavras | seu computador | ✅ |

## Tudo neste computador

Em **Assistente → Onde o Domus pensa → Tudo neste computador, sem internet**.

1. Instale o [Ollama](https://ollama.com) e baixe um modelo que veja imagens: `ollama pull qwen3.5:4b`. Se o configurado faltar, o Domus escolhe outro já instalado.
2. Instale a voz e a escuta, uma vez e com internet, cerca de 850 MB:

| Como você roda | Comando |
|---|---|
| WSL | `powershell -ExecutionPolicy Bypass -File .\RODAR-WSL.ps1 -Local` |
| Docker no Windows | `.\INICIAR.bat -Local` 🟡 ainda não executado |
| Linux | `bash iniciar.sh --local` 🟡 ainda não executado |

- As suas escolhas e a chave do Gemini voltam quando você sai do modo.
- Sem essa instalação, o modo funciona por texto, câmera, rosto e aparelhos.
- Pesquisa na internet fica desligada. A Sonoff e outras marcas podem precisar da internet por conta própria.
- O modo impede as saídas do **Studio**. Não desliga a rede de outros programas, como o Ollama, o Home Assistant e o navegador.

## Quanto muda na prática

Medido em 26/12/2026: 12 núcleos e RTX A2000 12 GB **ocupada por outro treinamento**, então os tempos do modelo local são piores que o normal. Fala sintética.

| | Gemini | Tudo local |
|---|---|---|
| Pedidos sobre aparelhos certos | 19 de 19 | 19 de 19, `qwen3.5:4b` |
| Resposta de texto | ~1 a 2 s | 1,4 a 4,5 s, com o modelo já carregado |
| Ouvir uma frase | não medido em separado | ~2,6 s, no processador |
| Começar a falar | não medido em separado | 0,4 a 1,2 s |
| Descrever a cena | acertou o lado e o objeto no teste | em duas rodadas, errou o lado em uma e o objeto nas duas |
| Sem internet | não funciona | funciona |

Repetir: `tests/bench/chat_real.py`. O maior ganho do Gemini está em **ver**; a diferença em **comandar a casa** foi nula neste teste.

## Licenças

| Modelo | Licença | Observação |
|---|---|---|
| Whisper, faster-whisper | MIT | |
| Kokoro-82M | Apache-2.0 | O programa que o executa, sherpa-onnx 1.13.8, inclui o espeak-ng, **GPL-3.0**. Confira antes de distribuir uma imagem com a voz local |
| YuNet, SFace, CAM++ | MIT, Apache-2.0, Apache-2.0 | [rostos](../rostos/decisoes.md), [vozes](../vozes/decisoes.md) |
| MiniLM-L12 multilíngue | Apache-2.0 | conversão ONNX de `Xenova` |
| YOLOX-S | Apache-2.0 | [rotinas](../rotinas/decisoes.md) |
| Qwen, Gemma e outros do Ollama | cada um tem a sua | Confira na página do modelo |

Os arquivos baixados têm SHA-256 fixado em `studio/local_voice.py`, `faces.py`, `speakers.py`, `people.py` e `meaning.py`.
