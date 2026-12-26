# Decisões

## 26/12/2026 · Configuração automática

Origem: o usuário abriu a tela e não sabia onde gerar o token no Home Assistant.

| Decisão | Por quê |
|---|---|
| Usar as rotas de primeiros passos e de integrações do próprio Home Assistant | São as mesmas do site dele; nada é escrito direto nos arquivos |
| Página de entrada do Home Assistant em vez de pedir a senha | Funciona com verificação em duas etapas |
| Acesso de longa duração chamado "DomusMind" | A pessoa vê e revoga no perfil dela |
| Estatísticas de uso do Home Assistant não são ligadas | Ninguém autorizou |
| Ajudante no Windows | Docker e WSL não recebem os anúncios da rede |
| Sem cômodo no Home Assistant, sugere o que aparece no nome do aparelho (`house.py:devices`) 🟡 sem teste próprio | A Sonoff chega sem cômodo |
| Autorizar também libera ligar e desligar | Antes eram duas telas, e a pessoa parava no meio |

**Verificado:** Home Assistant 2026.12.3 real, novo e temporário: conta, acesso, aparelhos simulados, integrações e entrada pela página. Na rede do
usuário, o radar achou um aparelho da Amazon.

## Limites

- 🔴 Falta testar com aparelho físico, com a Sonoff e com **Ligar para mim** no Docker.
- 🟡 Sonoff e Tuya raramente se anunciam: o caminho é a conta da marca.
- 🟡 O acesso tem poder de administrador, necessário para adicionar integrações.
- 🟡 Só luzes, tomadas e interruptores. TV, ar-condicionado e cortina ficam de fora.
- 🟡 Algumas integrações não têm tradução e aparecem em inglês.
