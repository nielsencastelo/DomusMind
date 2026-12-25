# Decisões

## 25/12/2026 · Acesso à Platform (CC1)

Origem: plano de implementação; o histórico não pode existir numa API aberta.

| Decisão | Por quê |
|---|---|
| Desligado por padrão, com `AUTH_REQUIRED` | O frontend ainda não tem entrada; ligar agora o quebraria |
| Cookie em vez de token no navegador | `<img>` de vídeo e WebSocket não enviam cabeçalho; script não lê o cookie |
| Token opaco no banco, não JWT | Revogar vale na hora |
| scrypt da biblioteca padrão | Sem dependência nova |
| CORS só para origens listadas quando ligado | Antes, qualquer site lia as respostas |
| Papéis simples; áreas só em terminais | O modelo atual não tem permissão por câmera para pessoas |
| Rotas de eventos publicadas antes da coleta | A tela é feita contra respostas reais |

**Verificado:** 16 testes de acesso e 1 de migração em PostgreSQL 16 com pgvector. 🔴 Não foi testado no Docker nem com o frontend real.

## Pendências

- 🔴 Mudar o padrão para `true` quando a CX1 for integrada.
- 🔴 A Platform **não tem modo local estrito**: a cadeia padrão começa pelo Gemini. Só o Studio tem. O código novo não faz saída externa.
- 🔴 A memória da Platform é comum a todas as pessoas, inclusive nas respostas do chat. Separar é a CC3.
- 🟡 Conversas anteriores a ligar o acesso não aparecem no histórico de cada pessoa, pois não têm dono.
- 🟡 O limite de tentativas fica em RAM e, atrás do nginx, vê todos como o mesmo endereço. Ele conta por nome.
