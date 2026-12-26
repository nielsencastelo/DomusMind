# Decisões

## 26/12/2026 · Memória e histórico no Studio

Origem: o usuário usa só o Studio e pediu para trazer só o melhor da Platform.

| Decisão | Por quê |
|---|---|
| Trazer as regras de `facts.py` e a ideia do histórico, não os serviços | A Platform exige PostgreSQL, Redis, conta e login para o mesmo resultado |
| Sem banco vetorial nem RAG | São até 300 fatos curtos: cabem na pergunta ou se acham por palavras. Rever se virar biblioteca de documentos |
| O modelo interpreta o pedido em formato fixo; o servidor decide e grava | Entende "não gosto mais de…" sem dezenas de regras |
| Só consulta o modelo a mais quando a fala lembra um pedido de memória | Pergunta comum continua com a mesma velocidade |
| O histórico vai ao modelo só quando a pergunta fala do passado | Custo e privacidade |
| Uma imagem isolada não cria visita; até 45 s sem ver é a mesma visita | Engano do detector e gente que sai do quadro |
| Conversas desligadas por padrão | Há outros moradores |

**Medição:** `recall_real.py` 12 de 12 conversas; guardar e corrigir em cerca de 1 s.
🟡 O filtro de senhas é por palavras: um código sem a palavra "senha" passa.
🟡 Apagar não alcança cópias de segurança do volume.
