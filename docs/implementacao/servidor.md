# Registro · servidor

## 25/12/2026 · Rostos no Studio

- **Branch e base:** `main`, a partir de `46bef81`. O SHA entregue é o último commit que toca este arquivo.
- **Contrato:** [contrato.md](contrato.md) v1 e [rosto.openapi.json](rosto.openapi.json), gerado por `scripts/contratos.py rosto`.
- **Arquivos:** `studio/faces.py` e `test_faces.py` (novos), `studio/server.py`, `studio/Dockerfile`, `studio/.gitignore`, `tests/run_wsl.sh`, `tests/docker_studio.py`, `tests/bench/`, `docs/`.
- **Testes:** `bash tests/run_wsl.sh` antes: 9 suítes verdes. Depois: 10 suítes verdes, com `studio:faces` (16 testes).
- **Modelos reais:** medições em [../rostos/decisoes.md](../rostos/decisoes.md).
- **Hardware:** nenhum teste com webcam ou pessoas.
- **Permissões e retenção:** recurso desligado por padrão; `faces.bin` cifrado, sem fotos. Sem dependência Python nova; dois modelos, 39 MB.
- **Reversão:** voltar a versão basta, pois `settings.bin` não mudou. Não executada com a 1.1.0 real.
- **Bloqueio:** imagem Docker não construída, porque o Docker Desktop estava fechado.

## 25/12/2026 · Vozes no Studio, segunda sugestão e resumo dos avisos

- **Contrato:** v5.
- **Arquivos:** `studio/speakers.py`, `studio/web/speakers.js`, `studio/server.py`, `studio/faces.py` (cadastro compartilhado), `backend/app/services/proposals.py`, `alerts.py`.
- **Testes:** `studio/test_speakers.py` (14), `test_home.py` (13), `check_panel.py` e `check_home.py`. Modelo real em [vozes](../vozes/decisoes.md).
- **Permissões e retenção:** vozes desligadas por padrão, em `speakers.bin` cifrado, sem gravações. Dependência nova: `onnxruntime`.
- **Reversão:** voltar a versão basta; o arquivo novo é ignorado e `settings.bin` não mudou.
- **Pendências:** Docker, pessoas ao microfone.
