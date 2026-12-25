# Decisões

## 25/12/2026 · Reconhecimento facial no Studio

Origem: pedido do usuário para o Domus cadastrar a face e identificar o usuário.

| Decisão | Por quê |
|---|---|
| No Studio, não na Platform | A Platform não tem autenticação; o Studio tem token, cofre e webcam |
| YuNet (MIT) e SFace (Apache-2.0) pelo OpenCV | Já vem no `opencv-python-headless` instalado; sem dependência nova e sem GPU |
| Serve para tratar pelo nome, não para entrar | Não há prova de vida |
| 3 a 5 fotos, valendo a mais parecida | Tolera pose e luz diferentes |
| Autorização própria para dizer o nome ao Gemini | Autorizar fotos não é autorizar identidade |
| Limiar 0,42 e margem 0,05 entre pessoas | Medição abaixo; o valor sugerido pelo OpenCV é 0,363 |

**Medição do limiar:** LFW, 3.000 pares iguais e 3.000 diferentes, `bench_faces.py … 3000`.

| Limiar | Não reconhece | Confunde pessoas |
|---|---|---|
| 0,363 | 1,87% | 0,100% |
| 0,40 | 2,83% | 0,033% |
| **0,42** | **3,40%** | **0 em 3.000** |
| 0,45 | 4,70% | 0 em 3.000 |

Zero em 3.000 não é impossível: indica menos de cerca de 0,1% por comparação, e o risco cresce com mais pessoas cadastradas.

**Fluxo HTTP com os modelos reais** (`faces_real.py`): 10 cadastrados, 90 de 90 fotos certas; 200 desconhecidos, nenhum confundido;
mediana de 24 ms no processador; nenhuma saída de rede.

**Limites da medição:** a LFW tem fotos de imprensa, quase todas de adultos. 🔴 Não foram medidos webcam, pouca luz, crianças,
parentes parecidos, óculos escuros nem diferenças entre grupos de pessoas. A margem de 0,05 e os limites de qualidade (tamanho, luz, nitidez) são 🟡
escolhas sem medição própria.

**Compartilhado com as vozes:** `faces.Book` guarda as regras de cadastro dos dois. Mudança ali afeta [vozes/](../vozes/README.md) também.

## Pendências

- 🔴 Construir a imagem Docker: o Docker Desktop estava fechado. O passo `python faces.py` foi testado à parte, em pasta limpa.
- 🔴 Teste com pessoas reais na webcam.
- 🔴 O Studio não tem contas: quem tem o token do painel vê e apaga todos os rostos.
