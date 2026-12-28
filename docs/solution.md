# Solução, PoC Estática e Alternativas

## 1. Situação da Correção

Como a **causa raiz primária é física/elétrica** nos barramentos I2C traseiros (`10860000.hsi2c` e `10890000.hsi2c`), **nenhuma alteração em APK restaura os sensores traseiros `SAK2L4` (`0`) e `AK737x`/`S5K3M3` (`52`)**.

Respeitando o escopo aprovado pelo usuário — *"preparar patch smali mínimo de fallback em `build/` (sem modificar `/system` nem o dispositivo)"* — foi produzido um **patch Smali mínimo como prova de conceito (PoC) estática**, isolado na branch **`fix/camera-crash` (commit `b03dfc8`)** e **NÃO mergeado em `main`** por não ter validação em runtime e possuir limitações severas apontadas pelo `CAMERA-QA-FORENSICS`.

## 2. Arquivo e Método Modificados (PoC na Branch `fix/camera-crash`)

- **Arquivo original preservado em `main`:** `source/original-project/ShootingModeMap.smali.orig`
- **Alvo no APK decodificado (Apktool 3.0.3):** `smali_classes2/com/sec/android/app/camera/util/ShootingModeMap.smali`
- **Método:** `private static initializeBackCameraIdListMap()V`
- **Patch versionado em `fix/camera-crash`:** `patches/smali/0001-fallback-rear-seamless-zoom-to-ultrawide.patch`

```diff
--- source/original-project/ShootingModeMap.smali.orig
+++ analysis/apktool/SamsungCamera/smali_classes2/com/sec/android/app/camera/util/ShootingModeMap.smali
@@ -548,7 +548,7 @@
 
     move-result v1
 
-    const/16 v2, 0x14
+    const/16 v2, 0x65
 
     const/4 v3, 0x0
```

- **Comportamento anterior (`0x14` = `20`):** quando `SUPPORT_SEAMLESS_ZOOM=true`, `v2` aponta para o ID lógico `20` (que agrupa `0`, `52` e `50`). Como `0` e `52` falham no I2C, a abertura do app cai em `"Erro na câmera." (-5)` e `SIGSEGV` no HAL.
- **Comportamento proposto na PoC (`0x65` = `101`):** `CameraId.getDeviceId(101)` resolve `IntegerTag.BACK_WIDE_CAMERA_ID`, configurado como **`50`** (ultra-wide `S5K3P9`, foco fixo) em `camera-feature.xml`. A verificação byte-a-byte normalizada (`dexdump -d`, `tests/static/dex-method-equivalence.txt`) provou que **apenas 1 de 97.113 métodos** mudou em todo o APK (`classes.dex`: `50565/50565`, `classes2.dex`: `44875/44875` com `1` mudança, `classes3.dex`: `1673/1673`).

## 3. Artefatos da PoC em `build/` (Não Implantados)

| Artefato | SHA-256 | Assinatura |
|---|---|---|
| `original/apk/SamsungCamera.apk` | `3a9578167e0f4a2b47301ea6171a57a166246f48f3839c46eecb732d011b937d` | Samsung v2 (`34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42`) |
| `build/SamsungCamera-patched-unsigned.apk` | `e6b639c2950258e1c8f894d8e9749b9e7b43ee9b8905be983fe9df0ef1868183` | Não assinado |
| `build/SamsungCamera-patched-testkey.apk` | `21cfab0165e470236f26ed9d05998762701e404e118382ad38e6337bdf26cfdf` | Local `testkey` v3 (`93b8273965e5ce39d3b13eb3f1d8159d01112b4fbcd4178247c27014e058a831`, `zipalign -c 4 OK`) |

*O keystore efêmero usado para validar o pipeline de alinhamento/assinatura foi imediatamente excluído após gerar `SamsungCamera-patched-testkey.apk`.*

## 4. Por que a PoC NÃO foi Mergeada nem Implantada

A auditoria independente `CAMERA-QA-FORENSICS` (`tests/reports/camera-qa-forensics-report.md`) classificou o commit `b03dfc8` como **APROVADO apenas como PoC estática** e **REPROVADO para implantação em produção** por quatro razões objetivas:

1. **Efeito colateral de reutilizar `v2`:** a instrução `const/16 v2, 0x65` afeta `PHOTO (0)`, `VIDEO (1)`, `NIGHT (18)` e **`MULTI_RECORDING (33)`** (alto risco de falha/crash por esperar câmera lógica multi-sensor `['0','52','50']`), além de `HYPER_LAPSE (12)` condicionalmente. A lente ultra-wide (`50`) é foco fixo e pode não suportar todos os recursos declarados em `BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_*` (4K60, HDR10+, VDIS, `super_night`).
2. **Cobertura incompleta:** mais de 12 modos traseiros (`PRO`, `PANORAMA`, `SLOW_MOTION`, `FOOD`, `LIVE_FOCUS`, `SUPER_SLOW_MOTION`, `LIVE_FOCUS_VIDEO`, `SINGLE_TAKE_PHOTO`, `PRO_VIDEO`, `SINGLE_TAKE_VIDEO`, `AR_DOODLE`, `DUAL_RECORDING`, `QR`) continuam apontando para `0`, `23` ou `202` (quebrados).
3. **Acesso a ID oculto `50`:** quando testado via `CamDiag 50`, o `CameraService` respondeu `isHiddenCameraAvailable for this package : false` (`IllegalArgumentException: Unknown camera ID 50`). Sem a assinatura original Samsung, mesmo um APK reinstalado pode perder privilégio de acesso ao ID `50` e permissões `signature|privileged`.
4. **Barreira de assinatura (não contornada):** o APK re-assinado com `testkey` (`93b82739...`) não substitui o APK de sistema Samsung (`34df0e7a...`) via `adb install -r` (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`). Seguindo as regras de segurança da missão, **nenhuma verificação de assinatura, integridade ou permissão foi alterada ou contornada**.

## 5. Alternativas Consideradas

| Alternativa | Viabilidade / Decisão |
|---|---|
| **Reparo físico (inspeção/troca de módulo traseiro `SAK2L4`, atuador/tele `10890000.hsi2c`, flex ou placa)** | **Solução definitiva recomendada** para restaurar câmeras `0` e `52`. |
| **Workaround imediato no APK original (sem modificar nada)** | **Viável hoje.** Abrir diretamente a câmera frontal saudável (`ID 1`) usando o próprio `SamsungCamera.apk` via `AssistantActionActivity`. |
| **Patch Smali único (`v2: 0x14 → 0x65`)** | Produzido como PoC estática em `fix/camera-crash` (`b03dfc8`). Rejeitado para merge/deploy pelos motivos da Seção 4. |
| **Patch Smali granular por modo + ID público `2` (`CAMID_UW`)** | Tecnicamente mais seguro em tese, porém ainda esbarra na assinatura Samsung para substituir `/system/priv-app/SamsungCamera/SamsungCamera.apk` e não resolve `0`/`52`. |
| **Corrigir *null-check* em `/vendor/lib/libexynoscamera3.so`** | Evitaria o `SIGSEGV` secundário no teardown, mas não recuperaria os sensores traseiros (I2C `-121`) e exigiria modificar partição `/vendor` sem autorização. |
| **Criar outro aplicativo de câmera** | **Expressamente proibido** pela missão e não executado. |

## 6. Workaround Prático Sem Modificação (Câmera Frontal Original)

Com o `SamsungCamera.apk` original intocado, é possível abrir diretamente a câmera frontal saudável (`ID 1`, `S5K3J1`):

```bash
adb shell am start -a android.media.action.STILL_IMAGE_CAMERA \
  -n com.sec.android.app.camera/.executor.AssistantActionActivity \
  --ez com.google.assistant.extra.USE_FRONT_CAMERA true
```

*Também é recomendável liberar espaço urgentemente em `/data` (`99%–100%` ocupado) antes de qualquer intervenção ou uso contínuo.*

## 7. Solução Implantada (2026-12-27): Módulo Magisk `camera_ultrawide_fix`

Com acesso root (Magisk `26.3`), a solução prática recomendada e **validada em runtime** sem modificar `/system` nem re-assinar `SamsungCamera.apk` é o módulo Magisk **`camera_ultrawide_fix` (`v1.0.0`)** documentado em [`magisk-module.md`](magisk-module.md).

- Substitui apenas `/system/cameradata/camera-feature.xml` via Magic Mount (`46c0ae64ef15855d88132fc136adc6f212512bd7ae05534e74f0e4f1da6b0312`).
- Redireciona `BACK_NORMAL_CAMERA_ID=50` com `SUPPORT_SEAMLESS_ZOOM=false`, `BACK_WIDE_CAMERA_ID=-1`, `BACK_TELE_CAMERA_ID=-1`, `SUPPORT_BACK_DUAL_PORTRAIT=false`, `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT=false` e `SUPPORT_BACK_WIDE_PRO=false`.
- `FOTO`, `VÍDEO`, alternância traseira ↔ frontal e captura real foram validados no `SM-G973F`; o pacote `build/camera_ultrawide_fix-v1.0.0.zip` foi validado via `magisk --install-module` e testes unitários (`7/7 OK`).
