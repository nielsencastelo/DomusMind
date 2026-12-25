# Decisões

## 25/12/2026 · Acesso à Platform

Origem: o histórico não pode existir numa API aberta.

| Decisão | Por quê |
|---|---|
| Desligado por padrão, com `AUTH_REQUIRED` | Quem atualiza ainda não tem conta; ligar sozinho deixaria todos de fora |
| Cookie em vez de token no navegador | `<img>` de vídeo e WebSocket não enviam cabeçalho; script não lê o cookie |
| Token opaco no banco, não JWT | Revogar vale na hora |
| scrypt da biblioteca padrão | Sem dependência nova |
| CORS só para origens listadas quando ligado | Antes, qualquer site lia as respostas |
| Papéis simples; áreas só em terminais | O modelo atual não tem permissão por câmera para pessoas |

**Verificado:** 16 testes de acesso e 1 de migração em PostgreSQL 16 com pgvector. A tela foi testada no Chrome com o build real do frontend. 🔴 Não foi testado no Docker.

## Pendências

- 🔴 Mudar o padrão para `true`: a tela já existe, mas quem atualiza sem criar conta ficaria do lado de fora. Decisão do usuário.
- 🔴 A Platform **não tem modo local estrito**: a cadeia padrão começa pelo Gemini. Só o Studio tem. O código novo não faz saída externa.
- 🟡 Os "Documentos e memórias comuns" valem para todas as pessoas. O que é de cada uma fica em [memória](../memoria/README.md).
- 🟡 Conversas anteriores a ligar o acesso não aparecem no histórico de cada pessoa, pois não têm dono.
- 🟡 O limite de tentativas fica em RAM e, atrás do nginx, vê todos como o mesmo endereço. Ele conta por nome.
