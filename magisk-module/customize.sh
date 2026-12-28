# customize.sh - S10 Camera Ultrawide Fallback (SM-G973F / beyond1)
ORIG_SHA="cf2083361c79853c33b195a7bf5381b8702b14330c43add8c89fb2f8e0f98129"
V100_SHA="46c0ae64ef15855d88132fc136adc6f212512bd7ae05534e74f0e4f1da6b0312"
PATCH_SHA="875b68d35751ba038fab6aa8d3e2cb2aecd7a9490b1b1c6480d1f0452943d25b"
TARGET="/system/cameradata/camera-feature.xml"
PREFS="/data/data/com.sec.android.app.camera/shared_prefs/com.sec.android.app.camera_preferences.xml"
MODEL="$(getprop ro.product.model 2>/dev/null)"
DEVICE="$(getprop ro.product.device 2>/dev/null)"

ui_print "- Dispositivo detectado: ${MODEL:-desconhecido} (${DEVICE:-desconhecido})"
if [ "$DEVICE" != "beyond1" ] && [ "$MODEL" != "SM-G973F" ]; then
  abort "! Este modulo e especifico para Samsung Galaxy S10 (SM-G973F / beyond1)."
fi

if [ -f "$TARGET" ]; then
  CUR_SHA="$(sha256sum "$TARGET" 2>/dev/null | cut -d" " -f1)"
  if [ "$CUR_SHA" = "$ORIG_SHA" ]; then
    ui_print "- camera-feature.xml original confirmado (One UI 4.1 G973FXXUGHVJ5)."
  elif [ "$CUR_SHA" = "$V100_SHA" ]; then
    ui_print "- Atualizando modulo v1.0.0 -> v1.1.0 (correcao de video 60fps)."
  elif [ "$CUR_SHA" = "$PATCH_SHA" ]; then
    ui_print "- camera-feature.xml v1.1.0 ja esta ativo (atualizando metadados)."
  else
    ui_print "! AVISO: SHA-256 diferente do esperado ($CUR_SHA)."
    ui_print "! O modulo sera instalado, mas valide o app Samsung Camera apos reiniciar."
  fi
fi

if [ ! -f "$MODPATH/system/cameradata/camera-feature.xml" ]; then
  abort "! Arquivo system/cameradata/camera-feature.xml ausente no pacote."
fi

PKG_SHA="$(sha256sum "$MODPATH/system/cameradata/camera-feature.xml" | cut -d" " -f1)"
if [ "$PKG_SHA" != "$PATCH_SHA" ]; then
  abort "! Integridade invalida do camera-feature.xml no pacote ($PKG_SHA)."
fi

set_perm_recursive "$MODPATH/system" 0 0 0755 0644 u:object_r:system_file:s0
set_perm "$MODPATH/module.prop" 0 0 0644
set_perm "$MODPATH/auto_mount" 0 0 0644

# Evita que DimController.restoreDim restaure resolucoes 60fps (83/42/122/125) salvas antes do modulo
if [ -f "$PREFS" ]; then
  if grep -qE "name=\"back_camcorder(_wide|_pro)?_resolution\">(83|42|122|125)<" "$PREFS" 2>/dev/null; then
    ui_print "- Ajustando resolucao de video traseira salva (60fps -> 1080p30) para evitar crash."
    TMP_PREFS="${TMPDIR:-/data/local/tmp}/cam_prefs.sanitized"
    sed -E 's/(name="back_camcorder(_wide|_pro)?_resolution">)(83|42|122|125)</\113</g' "$PREFS" > "$TMP_PREFS" && cat "$TMP_PREFS" > "$PREFS"
    rm -f "$TMP_PREFS"
  fi
fi

ui_print "- Configuracao aplicada (Magic Mount, sem alterar /system):"
ui_print "  BACK_NORMAL_CAMERA_ID=50 | BACK_WIDE_CAMERA_ID=-1 | BACK_TELE_CAMERA_ID=-1"
ui_print "  SUPPORT_SEAMLESS_ZOOM=false | rear *_60FPS=false | super-vdis=false | hdr10=false"
ui_print "- Reinicie o aparelho para ativar o modulo."
