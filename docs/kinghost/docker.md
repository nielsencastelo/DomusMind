# Ponte em Docker: neste computador ou na VPS

A ponte é o site que recebe a Alexa e guarda a pergunta até o computador de casa buscar. É o mesmo código nos três lugares:

| Onde | Serve para | A Alexa real alcança? |
|---|---|---|
| Neste computador | testar sem publicar | não: a Amazon exige um endereço público com HTTPS |
| VPS | uso real, em contêiner | sim |
| KingHost | uso real, sem contêiner | sim; siga [README.md](README.md) |

Use só uma por vez: o Studio conversa com o endereço que estiver em `RELAY_URL`.

## Neste computador

Na pasta `kinghost`:

```powershell
py -3 domus/criar_env.py amzn1.ask.skill.pendente localhost,host.docker.internal
docker compose up -d --build
```

Abra <http://localhost:8090>: deve aparecer "Domus no ar.". Em `studio/.env`, acrescente a linha `RELAY_TOKEN` mostrada e:

```env
RELAY_URL=http://host.docker.internal:8090
```

Execute `./INICIAR.ps1` na raiz. No painel, ative a ponte de voz em **Assistente**. Depois, no lugar da Alexa:

```powershell
docker compose exec ponte python manage.py simular "quanto é sete vezes oito"
```

Se responder que não autorizou ou que não concluiu, cadastre em **Terminais** o código que aparece como pendente, com o tipo
**Echo original**. Se a IA for o Gemini, marque também **Permitir que este terminal use o Gemini**.

## Na VPS

Precisa de Ubuntu ou Debian, com as portas 80 e 443 livres.

1. **Endereço.** No DNS do domínio, crie um registro **A** de `domus` para o IP da VPS. Exemplo: `domus.nazaap.com`. O site atual,
   na KingHost, não muda. Só para testar, dispensa DNS: `1-2-3-4.sslip.io`, trocando pelos números do IP.
2. **Envio.** Na raiz do projeto, em um clone limpo ou sem `kinghost/domus/.env` de testes:

   ```powershell
   scp -r kinghost root@IP_DA_VPS:/opt/domus
   ```

3. **Instalação.** Na VPS:

   ```bash
   cd /opt/domus
   bash vps.sh domus.nazaap.com amzn1.ask.skill.SEU_ID
   ```

   O script instala o Docker se faltar, cria as senhas, liga a ponte e obtém o certificado HTTPS. Ainda sem a skill? Omita o ID e
   repita o comando com ele depois; as senhas não mudam.
4. **Casa.** Em `studio/.env`, ponha `RELAY_URL=https://domus.nazaap.com` e o `RELAY_TOKEN` mostrado. Execute `./INICIAR.ps1`.
5. **Skill.** Em **Endpoint**, use `https://domus.nazaap.com/alexa/`, com a barra final. O restante está no
   [guia da Alexa](../alexa/README.md).

Autorizar um Echo, na VPS:

```bash
cd /opt/domus
docker compose exec ponte python manage.py aparelhos
docker compose exec ponte python manage.py aparelhos --autorizar CODIGO
```

## Cuidados

- `domus/.env` e `.env` ficam fora do Git, da imagem e do ZIP. Não os envie por chat.
- Só o HTTPS fica público. A porta 8090 atende apenas a própria máquina.
- `docker compose down` desliga e mantém os aparelhos autorizados. Com `-v`, eles são apagados.
- Prefira entrar na VPS com chave SSH a usar a senha de root.
