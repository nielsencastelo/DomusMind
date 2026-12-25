#!/usr/bin/env bash
# Rede descartável. Não altera interfaces do host, serviços ou volumes.
set -euo pipefail
cd "$(dirname "$0")/.."
exec unshare --user --map-root-user --net bash -eu -c '
  ip link set lo up
  test "$(ls /sys/class/net 2>/dev/null | wc -l)" -ge 1
  test "$(ip -o link show | wc -l)" -eq 1
  test -z "$(ip route show default)"
  echo "Rede de teste isolada, somente loopback"
  # O PostgreSQL dos testes recusa root, mesmo o do namespace.
  unshare --user --map-user=1000 --map-group=1000 bash -eu -c "bash tests/run_wsl.sh; bash tests/upgrade_rollback.sh"
'
