# Arquitetura Real Encontrada

Esta documentação descreve exclusivamente componentes verificados no `SamsungCamera.apk` (`12.0.01.85`), nas configurações do sistema, em `/vendor/lib/libexynoscamera3.so` e nos logs do kernel do `SM-G973F` (`beyond1`).

## 1. Visão em Camadas

1. **Aplicação (`com.sec.android.app.camera`, `SYSTEM|PRIVILEGED`, `minSdk=31`, `targetSdk=31`):**
   - Activities de entrada relevantes: `com.sec.android.app.camera.Camera` (launcher traseiro padrão) e `com.sec.android.app.camera.executor.AssistantActionActivity` (aceita extra `com.google.assistant.extra.USE_FRONT_CAMERA=true`).
   - `com.sec.android.app.camera.util.ShootingModeMap`: `initializeBackCameraIdListMap()` mapeia cada modo traseiro para um `SparseIntArray` de `cameraId` lógicos usando flags de `Feature.get(BooleanTag.*)`. Na build `SM-G973F`, `SUPPORT_SEAMLESS_ZOOM=true` leva `PHOTO (0)`, `VIDEO (1)`, `NIGHT (18)` e `MULTI_RECORDING (33)` ao ID `20` (`0x14`).
   - `com.sec.android.app.camera.engine.request.CameraId`: `getDeviceId(int)` traduz constantes internas (`101` → `BACK_WIDE_CAMERA_ID` = `50`).
   - `com.samsung.android.camera.feature.DeviceFeature$1`: lê `SEC_FLOATING_FEATURE_CAMERA_CONFIG_CAMID_WIDE` (`0` em `/system/etc/floating_feature.xml`) para `BACK_NORMAL_CAMERA_ID` e `BACK_WIDE_CAMERA_ID` (`50` em `/system/cameradata/camera-feature.xml`). O alias público ultra-wide é `CAMID_UW=2` em `floating_feature.xml`.
   - `com.samsung.android.camera.core2.device.CamDeviceImpl`: wrapper Camera2 responsável por abertura, sessão e callbacks de erro.
   - `com.sec.android.app.camera.CameraErrorEventHandler`: `onError(int)` recebe `-5` (originado de `ERROR_CAMERA_DEVICE = 4`), exibe `"Erro na câmera."` (`0x7f1203e5`, `FINISH_ON_ERROR`) e encerra a atividade.
2. **Android Framework (SDK 31 / One UI 4.1):**
   - `CameraManager` / `CameraService` aplicam controle de visibilidade (`isHiddenCameraAvailable`), ocultando `20`, `21`, `23`, `50` e `52` de apps sem privilégio/assinatura Samsung.
3. **Vendor HAL (`/vendor/bin/hw/vendor.samsung.hardware.camera.provider@4.0-service`):**
   - Empilhamento observado nos tombstones: `camera.device@3.2-impl.so` / `vendor.samsung.hardware.camera.device@5.0-impl.so` → `unihal_main@2.1.so` (`CameraHalManager` / `MultiCameraManager` / `CameraDevice`) → `camera.exynos9820.so` (`HAL3_camera_device_close`) → `libexynoscamera3.so` (`ExynosCamera`, `ExynosCameraFrameFactoryBase`, `ExynosCameraFrameFactoryPreview`/`PreviewDual`, `ExynosCameraMCPipe`, `ExynosCameraPipe`).
4. **Kernel Linux (`4.14.113-Cruel Kernel`) e Sensores/Barramentos:**
   - `fimc-is` / V4L2 + driver `exynos5-hsi2c`:
     - `10860000.hsi2c` (`i2c-0`, `0-0010`): `SAK2L4` traseira principal wide (posição `0`, `4.32 mm`) — **FALHA** (`SDA/SCL LOW`).
     - `108D0000.hsi2c`: `S5K3M3` teleobjetiva CIS (`Rev. 0xA301`, posição `2`, `6.00 mm`) — **OK**.
     - `10890000.hsi2c` (`i2c-3`, `3-000f`): atuadores traseiros `AK737x` — **FALHA** (`SDA/SCL LOW`).
     - `10870000.hsi2c`: `S5K3P9` ultra-wide (`ID 2` público / `50` oculto, `1.80 mm`, foco fixo) — **OK**.
     - `10880000.hsi2c` + `108F0000.hsi2c`: `S5K3J1` frontal (`ID 1` / crop `3`, `3.30 mm`) — **OK**.

## 2. Diagramas PlantUML

Os diagramas reais desta arquitetura e dos fluxos investigados estão em `docs/diagrams/`:

- [`component-architecture.puml`](diagrams/component-architecture.puml) — componentes reais do APK ao hardware I2C.
- [`camera-init-sequence.puml`](diagrams/camera-init-sequence.puml) — inicialização traseira (`ID 20`) vs frontal (`ID 1`).
- [`camera-capture-sequence.puml`](diagrams/camera-capture-sequence.puml) — fluxo validado de captura na frontal (`20261224_041920.jpg`).
- [`camera-crash-sequence.puml`](diagrams/camera-crash-sequence.puml) — sequência real em 3 camadas até `isThreadRunning()+10` (`*(this + 0x25a0)`).
- [`camera-fallback-sequence.puml`](diagrams/camera-fallback-sequence.puml) — fluxo proposto na PoC estática (`fix/camera-crash` `b03dfc8`, não implantado).
- [`camera-class-diagram.puml`](diagrams/camera-class-diagram.puml) — classes e métodos auditados no DEX e em `libexynoscamera3.so`.
