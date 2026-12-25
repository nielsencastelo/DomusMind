# Registro · Claude Code

## 25/12/2026 · CC0 (parte de rostos) e CC7

- **Branch e base:** `main`, a partir de `46bef81`. O SHA entregue é o último commit que toca este arquivo.
- **Contrato:** [contrato.md](contrato.md) v1 e [rosto.openapi.json](rosto.openapi.json), gerado por `scripts/contrato_rosto.py`.
- **Arquivos:** `studio/faces.py` e `test_faces.py` (novos), `studio/server.py`, `studio/Dockerfile`, `studio/.gitignore`, `tests/run_wsl.sh`, `tests/docker_studio.py`, `tests/bench/`, `docs/`.
- **Testes:** `bash tests/run_wsl.sh` antes: 9 suítes verdes. Depois: 10 suítes verdes, com `studio:faces` (16 testes).
- **Modelos reais:** medições em [../rostos/decisoes.md](../rostos/decisoes.md).
- **Hardware:** nenhum teste com webcam ou pessoas.
- **Permissões e retenção:** recurso desligado por padrão; `faces.bin` cifrado, sem fotos. Sem dependência Python nova; dois modelos, 39 MB.
- **Reversão:** voltar a versão basta, pois `settings.bin` não mudou. Não executada com a 1.1.0 real.
- **Bloqueio:** imagem Docker não construída, porque o Docker Desktop estava fechado.
- **Próximo:** Codex faz CX7. Claude Code publica o contrato de eventos e segue com CC1 e CC2.
