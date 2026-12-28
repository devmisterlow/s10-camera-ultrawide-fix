#!/usr/bin/env bash
# Contorno temporário: sobrepõe camera-feature.xml por bind mount.
# Não grava em /system e some ao reiniciar o aparelho.
# Uso: ultrawide-workaround.sh status|apply|revert
set -euo pipefail
T=/system/cameradata/camera-feature.xml
D=/data/local/tmp/camera-feature.ultrawide.xml
ORIG=cf2083361c79853c33b195a7bf5381b8702b14330c43add8c89fb2f8e0f98129
SRC="$(cd "$(dirname "$0")/.." && pwd)/patches/resources/camera-feature.ultrawide.xml"
NEW=$(sha256sum "$SRC" | cut -d' ' -f1)
cur() { adb shell "su -mm -c 'sha256sum $T'" | cut -d' ' -f1; }
stop_app() { adb shell am force-stop com.sec.android.app.camera; }
case "${1:-}" in
  status) c=$(cur); [ "$c" = "$ORIG" ] && echo original || { [ "$c" = "$NEW" ] && echo contorno || echo "desconhecido: $c"; } ;;
  apply)
    [ "$(cur)" = "$ORIG" ] || { echo "arquivo atual não é o original; abortado" >&2; exit 1; }
    adb push "$SRC" "$D" >/dev/null
    adb shell "su -mm -c 'chown root:root $D && chmod 644 $D && chcon u:object_r:system_file:s0 $D && mount -o bind $D $T && mount -o remount,bind,ro $T'"
    [ "$(cur)" = "$NEW" ] || { echo "falha ao aplicar" >&2; exit 1; }
    stop_app; echo aplicado ;;
  revert)
    [ "$(cur)" = "$NEW" ] || { echo "contorno não está ativo" >&2; exit 1; }
    stop_app; adb shell "su -mm -c 'umount $T && rm -f $D'"
    [ "$(cur)" = "$ORIG" ] || { echo "falha ao reverter; reinicie o aparelho" >&2; exit 1; }
    echo revertido ;;
  *) echo "uso: $0 status|apply|revert" >&2; exit 2 ;;
esac
