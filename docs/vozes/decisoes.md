# Decisões

## 25/12/2026 · Reconhecimento de quem fala

| Decisão | Por quê |
|---|---|
| No Studio, junto dos rostos | Tem token, cofre e microfone; o cadastro reusa as mesmas regras |
| Modelo CAM++ bilíngue do [3D-Speaker](https://github.com/modelscope/3D-Speaker) (Apache-2.0), convertido pelo [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | O melhor dos três medidos, mesmo sem ser treinado em português |
| ONNX Runtime 1.22.1 (MIT) no processador | O OpenCV não abre esses modelos; não ocupa a GPU |
| Extração de características em NumPy | Evita outra dependência; diferença máxima de 0,00007 para o Kaldi |
| Limiar 0,60 e margem 0,05 | Nenhuma confusão na medição |
| 0,45 entre gravações do mesmo cadastro | Com 0,60, frases legítimas da mesma pessoa seriam recusadas |

**Medição:** [Multilingual LibriSpeech](https://huggingface.co/datasets/facebook/multilingual_librispeech) em português (CC BY 4.0), 40 pessoas, 3 gravações de até 5 s
no cadastro, 232 consultas por linha e 9.048 comparações entre pessoas diferentes. `bench_speakers.py`.

| Fala na consulta | Não reconhece | Desconhecido vira alguém |
|---|---|---|
| 1 s | 47,8% (por isso não é aceita) | 0 |
| 1,5 s | 16,4% | 0 |
| 2 s | 8,2% | 0 |
| 3 s | 2,2% | 0 |
| 3 s, com ruído | 13,8% | 0 |
| 5 s | 1,7% | 0 |

Com limiar 0,55 e 3 s, 0,9% dos desconhecidos já seriam confundidos.

| Modelo, 3 s de fala | Não reconhece com 0,60 | Com ruído |
|---|---|---|
| **CAM++ chinês e inglês** | 2,2% | 13,8% |
| CAM++ VoxCeleb | 6,5% e confunde 0,9% | 34,5% |
| ERes2Net VoxCeleb | 6,5% | 32,3% |

**Fluxo HTTP com o modelo real** (`speakers_real.py`): 10 cadastrados, 100 de 100 frases certas; 10 desconhecidos, 130 frases, nenhuma confundida;
mediana de 45 ms e p95 de 54 ms no processador; nenhuma saída de rede.

**Limites da medição:** são audiolivros, com voz calma, e só 13 das 40 pessoas foram consultadas com outra gravação de sessão diferente. A vida real é
mais difícil. O limiar foi escolhido na mesma base em que foi medido. 🔴 Não foram medidos microfone de casa, crianças, parentes, gripe, duas pessoas ao
mesmo tempo nem gravação tocada no alto-falante. Zero confusões aqui não significa impossível.

## Pendências

- 🔴 Construir a imagem Docker: o Docker Desktop estava fechado. As dependências foram instaladas e testadas no WSL com Python 3.12; a imagem usa 3.11.
- 🔴 Teste com pessoas ao microfone.
- 🔴 O Studio não tem contas: quem tem o token do painel vê e apaga todas as vozes.
