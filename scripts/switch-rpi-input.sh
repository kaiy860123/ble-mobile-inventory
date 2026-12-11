#!/usr/bin/env bash
# Explicit source selection. USB disconnects reconnect in-place; no silent model switch.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:-}"
if [[ "$EUID" != 0 ]]; then echo 'Run with sudo.' >&2; exit 2; fi
case "$ROOT" in *$'\n'*|*'"'*|*'%'*|*'\\'*) echo 'Unsupported project path' >&2; exit 2;; esac
case "$MODE" in
  serial|marker)
    CONFIG='config/site.serial.local.json'
    PORT="${2:-}"
    if [[ -z "$PORT" ]]; then IFS= read -r PORT < "$ROOT/config/private/usb-port.txt"; fi
    [[ "$PORT" == /dev/serial/by-id/* && "$PORT" != *'"'* && "$PORT" != *'%'* && "$PORT" != *$'\n'* && -c "$PORT" ]] || { echo 'USB by-id serial device unavailable' >&2; exit 2; }
    EXTRA=" --serial-port \"$PORT\""
    ;;
  ble) CONFIG='config/site.ble-backup.local.json'; EXTRA='' ;;
  *) echo 'Usage: sudo bash scripts/switch-rpi-input.sh marker|serial|ble [USB-by-id-path]' >&2; exit 2;;
esac
[[ -f "$ROOT/$CONFIG" && -x "$ROOT/.venv/bin/python" ]] || { echo 'Configuration/runtime missing' >&2; exit 2; }
cd "$ROOT"
# Fallible preflight precedes touching the live unit.
"$ROOT/.venv/bin/python" -c 'from ble_inventory.config import load_config; import sys; load_config(sys.argv[1])' "$CONFIG"
UNIT_DIR='/etc/systemd/system/ble-inventory.service.d'
OVERRIDE="$UNIT_DIR/60-input-source.conf"
BACKUP="$ROOT/config/private/service-switch-backups/$(date -u +%Y%m%dT%H%M%SZ)-$$"
mkdir -p "$BACKUP" "$UNIT_DIR"
systemctl cat ble-inventory > "$BACKUP/unit-before.txt"
HAD_PREVIOUS=0
if [[ -f "$OVERRIDE" ]]; then cp -- "$OVERRIDE" "$BACKUP/override-before.conf"; HAD_PREVIOUS=1; fi
TEMP="$(mktemp "$UNIT_DIR/.input-source.XXXXXX")"
trap 'rm -f -- "$TEMP"' EXIT
printf '[Service]\nExecStart=\nExecStart="%s/.venv/bin/python" -m ble_inventory.cli serve --mode %s%s --host 0.0.0.0 --config %s\n' "$ROOT" "$MODE" "$EXTRA" "$CONFIG" > "$TEMP"
chmod 644 "$TEMP"
mv -- "$TEMP" "$OVERRIDE"
rollback() {
  if [[ "$HAD_PREVIOUS" == 1 ]]; then cp -- "$BACKUP/override-before.conf" "$OVERRIDE"; else rm -f -- "$OVERRIDE"; fi
  systemctl daemon-reload
  systemctl restart ble-inventory
}
if ! systemctl daemon-reload || ! systemctl restart ble-inventory; then rollback; exit 1; fi
for attempt in {1..20}; do
  if "$ROOT/.venv/bin/python" - "$MODE" <<'PY'
import json,sys
from urllib.request import urlopen
try:
    v=json.load(urlopen('http://127.0.0.1:8080/api/state',timeout=2))
    assert v['input_mode']==sys.argv[1] and v['active'] and not v['input_error'] and v['source']=='physical'
    print(json.dumps({'input_mode':v['input_mode'],'scanner_id':v['scanner']['id'],'counts':v['counts']}))
except (OSError,ValueError,AssertionError,KeyError):
    raise SystemExit(1)
PY
  then echo "Input mode switched: $MODE. Previous unit saved: $BACKUP"; exit 0; fi
  sleep 1
done
echo 'Health check failed; restoring previous service command.' >&2
rollback
exit 1
