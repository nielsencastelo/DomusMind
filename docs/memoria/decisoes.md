# Decisões

## 25/12/2026 · Memória por pessoa

| Decisão | Por quê |
|---|---|
| Comandos por regras, só a frase inteira | Nada é guardado sem a pessoa pedir, e funciona sem modelo |
| PostgreSQL e pgvector que já existem | Sem banco novo: [D01](discovery/D01-graphiti.md) |
| Corrigir substitui, sem histórico de versões | O texto antigo não pode reaparecer |
| Compartilhar só pela tela, com confirmação | Uma frase mal entendida exporia um fato pessoal |
| Marcar as respostas que usaram memória | Apagar pelo horário falhou no teste: o relógio do WSL oscila |
| Entrar na pergunta só com modelo local | O padrão da Platform começa pelo Gemini |

## Limites

- 🟡 Com o padrão `LLM_FALLBACK_CHAIN=gemini,local,…`, a conversa comum **não usa** as memórias. "O que você lembra…" funciona sempre. Para usar: `LLM_FALLBACK_CHAIN=local`.
- 🟡 A pergunta digitada segue ao provedor configurado. Se ela mesma contém algo pessoal e a cadeia tem nuvem, isso sai. Os comandos de memória não saem.
- 🟡 "Documentos e memórias comuns" continuam valendo para todos e podem ir ao provedor configurado. A tela avisa.
- 🟡 Apagar não alcança backups do banco nem respostas já mostradas na tela de alguém.
- 🟡 O filtro de senhas é por palavras: um código sem a palavra "senha" passa.
