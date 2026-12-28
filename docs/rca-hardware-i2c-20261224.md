# Causa raiz: falha elétrica/física nos barramentos I2C traseiros (não é defeito do APK)

- **Dispositivo real:** Samsung Galaxy S10 `SM-G973F` (`beyond1` / `beyond1ltexx`, Exynos 9820 `universal9820`), firmware `SP1A.210812.016.G973FXXUGHVJ5`, **Android 12 (SDK 31), One UI 4.1 (`40100`)**, patch de segurança `2022-10-01`, kernel `4.14.113-Cruel Kernel M SebastianSNRL v1.0 N +`.
- **Aplicativo:** `com.sec.android.app.camera` `12.0.01.85` (`versionCode=1200185000`), app de sistema privilegiado (`SYSTEM|PRIVILEGED`).
- **SHA-256 original:** `3a9578167e0f4a2b47301ea6171a57a166246f48f3839c46eecb732d011b937d` (dispositivo = cópia preservada em `original/apk/SamsungCamera.apk`).

## Cadeia causal confirmada (3 camadas)

1. **Camada 1 — Kernel / Barramento I2C (causa raiz primária):**
   - `10860000.hsi2c` (`i2c-0`, `0-0010`, sensor principal traseiro `SAK2L4`, posição `0`): `tx timeout`, `SDA line : LOW, SCL line : LOW`, `SCL line is still LOW!!!`, `sensor_cis_check_rev:274:fimc_is_sensor_read is fail, (ret -121)` e `fimc_is_sensor_s_input(0, 0):-11`.
   - `108D0000.hsi2c` / `10890000.hsi2c` (posição `2`, teleobjetiva `S5K3M3` + atuador `AK737x` em `3-000f` / `ADDR 0x07003c00`): a revisão do sensor CIS **respondeu** (`sensor_cis_check_rev : Sensor version. Rev. 0xA301`), mas a inicialização do **atuador** em `10890000.hsi2c` falhou com `SDA line : LOW, SCL line : LOW`, `tx timeout` e `v4l2_actuator_call(init) is fail(-121)` -> `fimc_is_sensor_s_input(2, 0):-121`.
   - A falha persistiu após o reboot `reboot,userrequested,1798018807` (`2026-12-23 06:40:07 -0300`), descartando travamento transitório apenas de processo.
2. **Camada 2 — Vendor HAL (`libexynoscamera3.so`, bug secundário no teardown):**
   - Ao fechar após falha de inicialização (`exynos_v4l2_s_input fail` -> `m_createSensorNode() fail` -> `m_previewFrameFactory->create() failed`), `ExynosCameraMCPipe::destroy()` (`0xd298f`, `+66`) chama `ExynosCameraMCPipe::isThreadRunning()` (`vaddr 0xd4b34`, `file offset 0xd3b34`).
   - Ambos os ponteiros `*(this + 0x25a0)` e `*(this + 0x25a4)` carecem de *null-check* (assim como `*(this + 0x1bc)` em `ExynosCameraPipe::isThreadRunning()` em `0xdc41e`).
   - **Precisão auditada pelo `CAMERA-QA-FORENSICS`:** nos tombstones `03`, `06`, `07`, `08`, `22` e `24`, o crash real ocorre em **`isThreadRunning()+10` (`0xd4b3f`)**, que desreferencia **`*(this + 0x25a0)`** (primeira chamada, `0xd4b3e`), passando `NULL` para `android::Thread::isRunning() const` -> `pthread_mutex_lock(0xc)` -> `SIGSEGV (SEGV_MAPERR)`. (Não ocorre em `+28`/`0xd4b50`, que lê `*(this + 0x25a4)`.)
3. **Camada 3 — Aplicativo (`SamsungCamera.apk`):**
   - `ShootingModeMap.initializeBackCameraIdListMap()` mapeia os modos traseiros padrão para o ID lógico `20` (`0x14`), que agrupa `0`, `52` e `50`. Quando `openCamera("20")` recebe `ERROR_CAMERA_DEVICE (4)`, `CameraErrorEventHandler.onError(-5)` exibe `"Aviso" / "Erro na câmera."` (`FINISH_ON_ERROR`) e encerra o app, impedindo acesso direto às câmeras saudáveis (`1`/`3` frontal e `2` ultra-wide).

## Progressão dos contadores `hwparam`

| Módulo / Campo | Coleta inicial (`logs/samsung-camera-hwparam.txt`) | Auditoria QA pré-reprodução (`04:21`/`04:24:40`) | Após reprodução QA (`04:24:50`) |
|---|---|---|---|
| `rear_hwparam` (`I2CR_SEN`) | `4` | `7` | **`8`** |
| `rear3_hwparam` (`I2CR3_AF`) | `4` | `6` | **`7`** |
| `rear3_hwparam` (`I2CR3_SEN`) | `0` | `0` | `0` |
| `rear2_hwparam` (todos os campos) | `0` | `0` | `0` |
| `front_hwparam` (todos os campos) | `0` | `0` | `0` |

## Linha do tempo EXIF (`DCIM/Camera`)

- `2026-12-07 16:37:35`: última foto confirmada na traseira principal (`4.32 mm`, `f/2.4`, `4032x1908`, `SAK2L4`).
- `2026-12-14 22:31:07`: última foto confirmada na teleobjetiva (`6.00 mm`, `f/2.4`, `4032x1908`).
- `2026-12-18 00:01:10`: tombstone retido mais antigo analisado (`logs/tombstone_03.txt`).
- `2026-12-23 22:19:13` e `2026-12-24 04:19:21`: fotos capturadas normalmente na frontal (`3.30 mm`, `f/1.9`, `2944x2208`, `S5K3J1`).

## Limites da evidência

O log de kernel não distingue com 100% de certeza entre módulo de câmera defeituoso, conector/flex solto ou falha de alimentação/pull-up I2C na placa-mãe; essa separação exige inspeção física. Não foi testado outro firmware/kernel. As câmeras `1` (frontal), `2` (ultra-wide pública) e `3` (frontal crop) abrem e capturam quadros normalmente.
