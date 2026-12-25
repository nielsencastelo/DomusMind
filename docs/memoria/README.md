# Memória que a pessoa controla

Fatos que alguém da casa pediu para lembrar, na Platform. É diferente dos "Documentos e memórias comuns" da mesma tela, que valem para todos.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim, limites e pendências |
| [discovery/D01-graphiti.md](discovery/D01-graphiti.md) | Comparação com um banco de grafos |
| [../implementacao/contrato.md](../implementacao/contrato.md) | Rotas e erros |

| Código | Papel |
|---|---|
| `backend/app/services/facts.py` | Comandos, leitura, correção e exclusão |
| `backend/app/api/v1/facts.py` | Rotas `/facts` |
| `backend/app/agents/orchestrator.py` | Quando uma memória entra na pergunta ao modelo |
| `backend/alembic/versions/006_facts.py` | Tabela `facts` |
| `frontend/src/components/facts.tsx` | Tela Memória |

**Situação (25/12/2026):** pronta no servidor e na tela. Exige uma conta: [acesso](../acesso/README.md).

## Usar

| Fale ou escreva | Resultado |
|---|---|
| "Lembre que a reunião da escola é às 10h" | Guarda como pessoal |
| "O que você lembra sobre a reunião?" | Responde sem modelo de linguagem |
| "Corrija que a reunião é às 11h" | Substitui a anterior. Se houver dúvida sobre qual, pergunta |
| "Esqueça a reunião" | Apaga |

Também em inglês e espanhol. Compartilhar com a casa, definir validade e expiração é só na tela **Memória**.

| Tipo | Quem lê | Quem altera |
|---|---|---|
| Pessoal | Só quem criou, nem o administrador | Quem criou |
| Compartilhada | As pessoas da casa | Quem criou ou um administrador |

Aparelhos compartilhados (terminais) não leem nenhuma das duas.

- **Válida até:** depois disso continua na lista, mas não é usada.
- **Apagar em:** depois disso é removida.

## Desligar e apagar

- "Esquecer todas as minhas" apaga as suas, inclusive as compartilhadas. Desativar uma conta não apaga.
- Remover as tabelas, **com o conteúdo**: `alembic downgrade 005`. Remove também sugestões e avisos.
