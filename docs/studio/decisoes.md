# Decisões

## 24/12/2026 · Studio 1.1

Origem: pedido de implementação da 1.1. Efeito verificado em [VALIDACAO.md](../voice-1.1/VALIDACAO.md).

| Decisão | Por quê |
|---|---|
| Módulos separados só para configuração, gravação, política e tarefas | `server.py` segue como entrada e os testes da 1.0 continuam valendo |
| v2 em rota própria, ao lado da v1 | A Lambda em uso não precisa mudar no mesmo dia |
| Rota, câmera e ação por regras, sem modelo | Previsível e imune a texto em imagem |
| Terminal identificado pela origem, não pelo nome enviado | O nome pode ser copiado; a origem vem do Home Assistant ou da Lambda |
| `ASSIST_TOKEN` separado e opcional | A credencial da Lambda não fala por um satélite; instalações antigas seguem funcionando |
| v1 aceita perguntas locais até o primeiro Echo cadastrado | A atualização não derruba quem já usa a skill |
| Consulta repetida pelo mesmo `request_id` | Dispensa outra rota e evita captura dupla |
| Estado em RAM, sem Redis | Há um só processo; imagens não são gravadas |
| `think: false` no Ollama | O raciocínio consumia o limite e a resposta saía vazia |
| Resposta do componente sem streaming | A ponte só produz texto final |
| Rede do Home Assistant em `compose.ha.yaml` opcional | Quem não usa Home Assistant não precisa da rede |
| Frases da skill sem "entrada" | A câmera pode não ver a entrada |

**Revisão independente (Codex, concluída pelo Claude Code)**
- Visão pela v1 passou a exigir terminal cadastrado, e excluir o último Echo não reabre o acesso (`alexa_registered`).
- Local citado e desconhecido é recusado. Palavras como "casa", "mesa" e "frente" não contam como cômodo (`policy.py:NOT_PLACE`).
- Terminal simulado não alcança câmera nem dispositivo reais.

**Corrigido durante os testes:** uma origem já cadastrada ainda aparecia como pendente no painel (`server.py:unknown`).

**Pendente:** itens 🔴 de [limitacoes.md](limitacoes.md).
