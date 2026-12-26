# Decisões

## 26/12/2026 · Banco, busca por sentido, pessoas e auditoria

Origem: pedido do usuário por PostgreSQL com pgvector, lembrança como a de uma pessoa, reconhecer a Lara em outra conversa e todo o histórico no banco para auditoria.
Substitui, da entrada abaixo: sem banco vetorial, conversas desligadas por padrão e nada guardado sem pedido.

| Decisão | Por quê |
|---|---|
| PostgreSQL com pgvector em contêiner, sem Redis nem conta | Escolha do usuário; um serviço só |
| Uma tabela, texto cifrado, palavras e donos em código HMAC | Busca por palavra e por pessoa sem o banco ler o conteúdo |
| Vetores sem cifra | O pgvector precisa deles para buscar |
| Sem índice vetorial: compara todas | 20 mil conversas em cerca de 60 ms, sem perder resultado |
| MiniLM multilíngue, 135 MB com o vocabulário, e não E5-small | Fatos: 17 contra 15 de 20 em primeiro lugar, e separa melhor assunto alheio |
| Corte de 0,30 para lembrar sem pedirem | As conversas certas ficam entre 0,27 e 0,79; trecho a mais custa pouco e o modelo ignora |
| Fatos e acontecimentos também em RAM; conversas só no banco | Resposta rápida sem limite de conversas |
| Aprender lê só a fala da pessoa, depois da resposta | Não atrasa a conversa e texto de página ou imagem não vira memória |
| O nome de quem fala é escrito aqui ("do usuário" vira "de …") | O leitor não precisa saber quem falou |
| Rosto só depois de um "sim", com a assinatura esperando em RAM | Dado biométrico de outra pessoa |
| Histórico (`log`) separado do que lembra (`talk`) | A auditoria fica completa e o que foi esquecido não volta à conversa |

**Medição:** busca por conversa com outras palavras, 11 de 11 em primeiro lugar (`bench_meaning.py`, amostra pequena); `recall_real.py`, 20 de 20.
**Corrigido:** guardar um fato gravava as conversas pendentes sem vetor (`test_bank.py`); com a Lara na câmera, a resposta falava com ela e não dela.
🟡 O rosto apresentado na conversa tem uma ou duas amostras; o cadastro na tela Rostos usa cinco e reconhece melhor.
🟡 Gíria e apelido podem não ser achados: "meu bichinho" não achou "Thor".
🟡 Sem reconhecer quem fala, "minha filha" vira "filha do usuário", seja quem for.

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
