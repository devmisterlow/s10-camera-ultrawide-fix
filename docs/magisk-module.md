# Módulo Magisk — `S10 Camera Ultrawide Fallback` (`camera_ultrawide_fix`)

Solução **persistente, reversível e sem alteração de `/system` nem de assinatura do `SamsungCamera.apk`** para permitir abrir o aplicativo original `com.sec.android.app.camera` (`12.0.01.85`) no Samsung Galaxy S10 `SM-G973F` (`beyond1`, Android 12 / One UI 4.1 `G973FXXUGHVJ5`) quando os barramentos I2C traseiros `10860000.hsi2c` (`SAK2L4`, ID `0`) e `10890000.hsi2c` (`AK737x`/tele `52`) apresentam falha elétrica (`SDA LOW, SCL LOW`).

## 1. Por que Módulo Magisk (Magic Mount) em vez de Patch de APK?

- O `SamsungCamera.apk` original (`3a957816...`) mantém a assinatura oficial Samsung (`34df0e7a...`), preservando acesso privilegiado ao ID oculto `50` (`S5K3P9` ultra-wide).
- `CameraId.getDeviceId(0)` lê `IntegerTag.BACK_NORMAL_CAMERA_ID` diretamente de `/system/cameradata/camera-feature.xml`.
- O Magic Mount do Magisk sobrepõe apenas esse XML em tempo de boot (`u:object_r:system_file:s0`), sem gravar na partição `/system` e permitindo desativar/remover instantaneamente pelo app Magisk.

## 2. Alteração Mínima Aplicada (`patches/resources/camera-feature.ultrawide.patch`)

Original (`cf2083361c79853c33b195a7bf5381b8702b14330c43add8c89fb2f8e0f98129`) → `v1.1.0` validado (`875b68d35751ba038fab6aa8d3e2cb2aecd7a9490b1b1c6480d1f0452943d25b`):

| Chave em `camera-feature.xml` | Original | Módulo | Motivo |
|---|---|---|---|
| `SUPPORT_SEAMLESS_ZOOM` | `true` | `false` | Evita que `ShootingModeMap` abra o ID lógico `20` (que inclui `0` e `52`). |
| `BACK_NORMAL_CAMERA_ID` | *(ausente → `0`)* | `50` | Redireciona `CameraId.getDeviceId(0)` para a ultra-wide saudável `S5K3P9`. |
| `BACK_WIDE_CAMERA_ID` | `50` | `-1` | Evita ID duplicado `normal == wide`, que causava `IllegalArgumentException` em `ZoomLensListAdapter.isSelectedChild`. |
| `BACK_TELE_CAMERA_ID` | `52` | `-1` | Desativa a teleobjetiva (`AK737x` em `10890000.hsi2c`). |
| `SUPPORT_BACK_DUAL_PORTRAIT` | `true` | `false` | Evita abertura dual-câmera envolvendo `0`. |
| `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT` | `true` | `false` | Evita abertura dual-câmera envolvendo `0`. |
| `SUPPORT_BACK_WIDE_PRO` | `true` | `false` | Evita seletor de lente duplicada no modo Pro. |
| `BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_*_60FPS` (4 tags) | `true` | `false` | O sensor `S5K3P9` (`ID 50`) não possui modo 60fps no `fimc-is`, causando `m_setPipeInfo(W:32, H:64)` (`VIDIOC_S_FMT EINVAL`, `ret -38`) e `SIGABRT` em `ExynosCamera::m_transitState`. |
| `BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_*` (`super-vdis`, `seamless-zoom-support`, `hdr10`) | `true` | `false` | Desativa recursos exclusivos da câmera principal/multi-câmera incompatíveis com `ID 50`. |
| `SUPPORT_HYPER_LAPSE_SUPER_STEADY` | `true` | `false` | Evita Super Steady dependente da câmera principal/estabilização OIS. |

## 3. Estrutura e Build Reprodutível

Fonte única da verdade (XP — *Once and Only Once*): `patches/resources/camera-feature.ultrawide.xml`.

```text
magisk-module/
  META-INF/com/google/android/update-binary
  META-INF/com/google/android/updater-script
  auto_mount
  customize.sh
  module.prop
scripts/build-magisk-module.py
tests/unit/test_magisk_module.py
```

Gerar o ZIP flashável determinístico e atualizar `build/SHA256SUMS.txt`:

```bash
python3 -m unittest discover -s tests/unit -v
python3 scripts/build-magisk-module.py
```

Artefato gerado (`build/*.zip` está no `.gitignore`, rastreado por `build/SHA256SUMS.txt`):
- `build/camera_ultrawide_fix-v1.1.0.zip` (`5321 bytes`)
- SHA-256: `2d2928d72c285dec115ccd759b2ac3380b54e1054500aa6cf8df8f1cf92c26e2`

## 4. Instalação

### Opção A — App Magisk (UI)
1. Copie `build/camera_ultrawide_fix-v1.1.0.zip` para o aparelho.
2. Abra **Magisk → Módulos → Instalar do armazenamento** e selecione o `.zip`.
3. Reinicie o aparelho.

### Opção B — ADB + root
```bash
adb push build/camera_ultrawide_fix-v1.1.0.zip /data/local/tmp/
adb shell "su -c 'magisk --install-module /data/local/tmp/camera_ultrawide_fix-v1.1.0.zip'"
adb shell rm -f /data/local/tmp/camera_ultrawide_fix-v1.1.0.zip
adb reboot
```

O `customize.sh` verifica o modelo (`SM-G973F` / `beyond1`), valida os hashes SHA-256 (reconhecendo original e `v1.0.0`), aplica permissões `0755`/`0644` com contexto `u:object_r:system_file:s0` e sanitiza preferências antigas de 60fps (`83`/`42`/`122`/`125` → `13` / `1080p30`) em `com.sec.android.app.camera_preferences.xml` (pois `DimController.restoreDim` pode restaurá-las na troca frontal → traseira).

## 5. Verificação Pós-Instalação

```bash
adb shell "su -mm -c 'sha256sum /system/cameradata/camera-feature.xml'"
# esperado: 875b68d35751ba038fab6aa8d3e2cb2aecd7a9490b1b1c6480d1f0452943d25b
adb shell am start -n com.sec.android.app.camera/.Camera
adb shell "dumpsys media.camera | grep -A 4 'Active Camera Clients:'"
# esperado: Camera ID: 50 (ou Camera ID: 1 se aberta na frontal)
```

## 6. Reversão / Desinstalação

- Pelo app **Magisk**: desative ou remova **S10 Camera Ultrawide Fallback** e reinicie.
- Via ADB + root:
  ```bash
  adb shell "su -c 'touch /data/adb/modules/camera_ultrawide_fix/disable'" && adb reboot
  # ou remover permanentemente:
  adb shell "su -c 'rm -rf /data/adb/modules/camera_ultrawide_fix'" && adb reboot
  ```

## 7. Limitações e Observações

- **Não substitui reparo físico** dos sensores `0` (`SAK2L4`) e `52` (`AK737x`/`S5K3M3`); a lente ultra-wide (`50`) possui foco fixo (`1.80 mm`, `f/2.2`).
- **Modos secundários** com IDs fixos fora de `BACK_NORMAL_CAMERA_ID` (ex.: Retrato traseiro/`23`, Câmera lenta/`0`) podem continuar falhando na traseira.
- **Intermitência observada (2026-12-27):** antes do reboot, `CAMIR_ID`/`CAMIR3_ID` retornavam `"MIR_ERR"` com `SDA LOW, SCL LOW` em `10860000.hsi2c` e `10890000.hsi2c`; após o reboot, ambos passaram a ler `"MVNIUXX090101"` com erros zerados (sem abrir `0`/`52`). Desative o módulo e reinicie apenas se desejar testar se `0`/`52` voltaram.
- **Armazenamento:** `/data` estava em ~`100%` (`~876 MB` livres de `109 GB`).

## 8. Fluxo de Desenvolvimento (XP + Trunk-Based Development)

- Integração contínua direta na branch `main` (Trunk-Based Development) com commits pequenos e atômicos em Conventional Commits.
- Branch curta `fix/rear-ultrawide-config` integrada em `main` (`12f2666`).
- Branch `fix/camera-crash` (`b03dfc8`) preservada separadamente apenas como PoC estática Smali (não mergeada).
- Práticas XP aplicadas: fonte única da verdade (`patches/resources/camera-feature.ultrawide.xml`), design mínimo (XML + sanitização de preferências 60fps), testes automatizados de regressão (`tests/unit/test_magisk_module.py`, `8/8 OK`), build determinístico e validação real no dispositivo.
