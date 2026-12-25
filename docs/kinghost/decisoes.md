# Decisões

## 25/12/2026 · Ponte também em Docker

Origem: pedido do usuário, que tem KingHost (sem contêiner) e uma VPS.

| Decisão | Por quê |
|---|---|
| Mesmo código Django nos três lugares; muda só a entrada (`domus.wsgi` ou `wsgi_docker.py`) | Um só lugar para corrigir |
| Caddy na VPS | Obtém e renova o certificado sozinho |
| Um processo com 16 threads | Cada fala ocupa uma thread por até 5,5 s |
| Comando `simular`, só pelo terminal do servidor | Testa o caminho sem Alexa e sem abrir exceção na assinatura |
| Agente aceita `http://host.docker.internal` | É a própria máquina; qualquer outro endereço segue exigindo HTTPS |

**Verificado:** `test_simulated_question`; contêiner atrás do Caddy com HTTPS local; cadeia ponte, agente, Studio e Gemini reais,
em Docker, com respostas em cerca de 1,8 s. **Pendente** 🔴: `vps.sh` só foi conferido por sintaxe; falta executá-lo na VPS, com
domínio e certificado reais.

## 24/12/2026 · Site próprio no lugar de Lambda e túnel

Origem: pedido do usuário, que já hospeda sistemas Django na KingHost. O padrão de pastas veio desses sistemas.

| Decisão | Por quê |
|---|---|
| O computador de casa busca as perguntas | Dispensa túnel, porta aberta e domínio na Cloudflare |
| Consulta curta e repetida, rápida só durante a conversa | Uma conexão longa prenderia um processo da hospedagem compartilhada |
| SQLite próprio | Não usa os bancos dos outros sistemas; o volume é mínimo |
| Assinatura verificada com `asn1crypto` | `cryptography` é compilada e pode falhar com vários sistemas no mesmo Apache |
| Usa a ponte v1 do Studio | Mesmas permissões, recuperação por "resultado" e proteção contra repetição |
| Autorização por comando, não no `.env` | Não exige reiniciar o Apache |

**Verificado:** 13 testes em Python 3.9 com Django 4.2 e em 3.12 com Django 5.2; cadeia pública real da Amazon de 2023 aceita na
data certa; instalação refeita com `virtualenv` e `domus.wsgi`. Ida e volta local: mediana de cerca de 0,4 s, sem internet nem
modelo real.

**Pendente** 🔴
- Publicação na KingHost: versão do Python, endereço criado pelo painel e permissão de escrita só se confirmam lá.
- Teste com a Amazon e o Echo reais.

A Lambda continua disponível como alternativa, em [ALEXA.md](../voice-1.1/ALEXA.md).
