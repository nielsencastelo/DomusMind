# Voltar para a 1.0

A 1.0 recusa o arquivo de configuração da 1.1. Na primeira abertura, a 1.1 guarda o original cifrado em
`settings.v1.bak`, no mesmo volume. A reversão devolve esse arquivo.

**Preserve `studio/.env`.** Sem a mesma `STORAGE_KEY`, nada pode ser lido. Nunca use `docker compose down -v`.

Verificado no WSL com os dois servidores reais e dados sintéticos: `bash tests/upgrade_rollback.sh`.
Os comandos Docker abaixo **não foram executados**, porque o Docker Desktop estava desligado.

## Antes de atualizar

Copie `studio/.env` para um local seu, fora do projeto. Na pasta `studio`, copie também o volume:

```bash
docker compose stop studio
docker run --rm -v domus-studio_studio_data:/data:ro -v "$PWD/../../domus-backup:/b" python:3.11-slim \
  tar -czf /b/studio_data.tgz -C /data .
```

No PowerShell, use `${PWD}` no lugar de `$PWD` e escreva o segundo comando em uma linha só, sem a barra.

Guarde o `.env` e o arquivo do volume separados: juntos, eles revelam as credenciais.

## Reverter

1. Na pasta `studio` da **1.1**, pare o serviço e troque os arquivos. O da 1.1 fica guardado:

   ```bash
   docker compose stop studio
   docker compose run --rm --no-deps studio python -c "import shutil,os; os.chdir('/data'); os.stat('settings.v1.bak'); shutil.copy2('settings.bin','settings.v2.bin'); shutil.copy2('settings.v1.bak','settings.bin'); print('ok')"
   ```

2. Na pasta `studio` da **1.0**, com o mesmo `.env`, execute `docker compose up -d --build`. O projeto Docker tem o mesmo
   nome, então o volume é o mesmo.
3. Confira `http://localhost:8787/health` e entre com o mesmo `ADMIN_TOKEN`.

| Volta | Não volta |
|---|---|
| Câmera, chaves e permissões como estavam **no dia da atualização** | Mudanças feitas depois e cadastros de terminais, câmeras e entidades. Continuam em `settings.v2.bin` |

## Atualizar de novo depois de reverter

Cada nova migração guarda o original cifrado mais recente em `settings.v1.bak`. Se o conteúdo anterior
for diferente, o Studio primeiro o preserva em `settings.v1.<sha256>.bak`. Guarde cópias externas
antes de cada atualização e de cada reversão, inclusive do arquivo `settings.v2.bin` se já existir.

## Outras partes

| Parte | Como desfazer |
|---|---|
| Home Assistant | seção "Remover" de [INSTALACAO_HA.md](INSTALACAO_HA.md#remover) |
| Alexa | cole de volta `lambda_function.py` e `pt-BR.json` da 1.0; os da 1.1 também usam a v1 |
| Sonoff e rotinas | nada a fazer; não foram alterados |
| Backend | volte aos arquivos anteriores; não houve migração de banco |

Para suspender sem reverter, desmarque "Ativar a ponte de voz" no painel ou revogue o terminal.
