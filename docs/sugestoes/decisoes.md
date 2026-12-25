# Decisões

## 25/12/2026 · Sugestões e avisos

| Decisão | Por quê |
|---|---|
| Regras fixas, sem modelo de linguagem | Previsível, funciona sem GPU e não pode ser convencido por texto |
| Exportar YAML em vez de gravar no Home Assistant | A escrita real fica desativada nesta versão |
| Leitor próprio de `GET` | O [HA-MCP](https://github.com/homeassistant-ai/ha-mcp) exige um token com escrita; não achamos modo só leitura nem versão mínima documentada |
| Versão muda quando o cadastro muda | Aprovação antiga não vale para outros aparelhos |
| Avisos só no painel | Sem serviço externo nem mensagem indevida |

## Limites

- 🔴 Falta testar com Home Assistant real e com o Celery no Docker.
- 🟡 São duas regras de sugestão. Cada regra nova precisa caber em `allowed` ou ampliar a política com teste.
- 🟡 Reiniciar o worker por mais de 5 minutos reinicia a contagem de "luz ligada".
- 🟡 O texto dos avisos é fixo e em português; o resumo segue o idioma da tela.
- 🔴 O resumo foi testado com modelo simulado; a qualidade com modelo real não foi medida.
- 🟡 "Área externa" é reconhecida por palavras no nome do cômodo ou do aparelho (`OUTDOOR`).
