# Análise de Causa Raiz (Root Cause Analysis)

## 1. Conclusão Executiva

O fechamento inesperado do `SamsungCamera.apk` **não é causado por erro primário do código do APK nem por incompatibilidade com Android 16** (o aparelho roda Android 12 / One UI 4.1 original Samsung `G973FXXUGHVJ5`). Trata-se de uma **cadeia causal em 3 camadas**:

1. **Causa raiz primária (Hardware / Barramento I2C):** travamento elétrico (`SDA line : LOW, SCL line : LOW`) nos barramentos `10860000.hsi2c` (sensor principal traseiro `SAK2L4`) e `10890000.hsi2c` (atuadores traseiros `AK737x`, posição `2` / endereço `3-000f`), irrecuperável via GPIO recovery do driver `exynos5-hsi2c` e persistente após reboot.
2. **Causa raiz secundária (Bug nativo no vendor HAL `/vendor/lib/libexynoscamera3.so`):** ausência de *null-check* em `android::ExynosCameraMCPipe::isThreadRunning()` (`vaddr 0xd4b34`, `file offset 0xd3b34`) sobre `*(this + 0x25a0)` e `*(this + 0x25a4)`. Nos tombstones analisados, o crash ocorre em `isThreadRunning()+10` (`0xd4b3f`) ao desreferenciar **`*(this + 0x25a0)`** nulo no caminho de erro/fechamento.
3. **Fator terciário (Comportamento do `SamsungCamera.apk`):** os modos traseiros padrão (`PHOTO`, `VIDEO`, `NIGHT`, `MULTI_RECORDING`) abrem o ID lógico `20` (que depende de `0` e `52`). Ao receber `ERROR_CAMERA_DEVICE (4)` -> `onError(-5)`, `CameraErrorEventHandler` exibe `"Erro na câmera."` com `FINISH_ON_ERROR` e encerra a atividade, bloqueando o acesso direto às câmeras saudáveis (`1`/`3` e `2`).

## 2. Matriz de Hipóteses (Seção 8)

| Hipótese | Evidência | Teste | Resultado | Conclusão |
|---|---|---|---|---|
| **Permissão ou AppOps incorretos** | `tests/permissions/test6-permissions-audit.txt`, `logs/appops-camera.txt` | Auditoria `dumpsys package` + `appops` | `CAMERA` e `RECORD_AUDIO` `granted=true` (`foreground`); localização `false`; `WRITE_MEDIA_*` `deny` (normal no Android 12 scoped storage) | **DESCARTADA** |
| **Incompatibilidade de API (Android 16 / LineageOS 23)** | `ro.build.version.release=12`, `sdk=31`, `oneui=40100`, `minSdk=31`, `targetSdk=31` | Verificação de `getprop` e `AndroidManifest.xml` | Aparelho executa firmware oficial Samsung One UI 4.1 (`G973FXXUGHVJ5`), sem `ro.lineage.*` | **DESCARTADA** |
| **Bibliotecas nativas do APK ausentes / ABI incompatível** | `analysis/native-libraries/elf-audit.txt`, `21/21` `.so` em `lib/arm64-v8a/` | Auditoria ELF (`readelf`) e abertura da frontal no mesmo APK | Todas as libs resolvem dependências; câmera frontal (`ID 1`) abre e fotografa normalmente usando o mesmo APK | **DESCARTADA** |
| **Interferência de módulos Magisk** | Inspeção dos módulos (`GSZRAM`, `Yurikey`, `busybox-ndk`, `gsgcc`, `playintegrityfix`, `tcp_optimiser`, `tricky_store`, `zygisk_lsposed`, `zygisksu`) | Auditoria de scripts/overlays | Nenhum módulo altera câmera, I2C, GPIO ou reguladores | **DESCARTADA (sem evidência de causa)** |
| **Defeito de ciclo de vida apenas no APK** | `tests/runtime/test5-test7-results.txt`, `tests/camera/test4-alternation.txt` | 3 ciclos na frontal (`1`) + alternância `1→2→3→1→2→3` + abertura direta de `0` via `CamDiag` | `0` falha **mesmo fora do SamsungCamera** (`CamDiag 0` falha `-38` e derruba `provider@4.0-service`); `1`, `2`, `3` funcionam | **DESCARTADA como causa primária** (mantida como fator terciário de UX sem fallback) |
| **Falha nativa no Camera HAL (`libexynoscamera3.so`)** | `logs/tombstone_03.txt`, `22`, `24` e `06..08`; disassembly ARM Thumb-2 em `0xd4b34` (`file off 0xd3b34`) | Reprodução + inspeção com `readelf` e `rizin` | `SIGSEGV (SEGV_MAPERR, fault addr 0xc)` em `isThreadRunning()+10` (`0xd4b3f`), deref `*(this + 0x25a0) == NULL` durante `destroy()` | **CONFIRMADA (causa secundária no teardown após erro)** |
| **Falha física/elétrica em barramentos I2C traseiros** | `dmesg` (`10860000.hsi2c`, `10890000.hsi2c`), `hwparam` (`I2CR_SEN: 4→7→8`, `I2CR3_AF: 4→6→7`), EXIF timeline, reboot `06:40:07` | Reprodução controlada traseira vs sensores saudáveis (`1`, `2`, `3`) | Ambos os barramentos travam com `SDA=LOW, SCL=LOW` e `ret -121`; falha persiste após reboot e não afeta `10870000` (`2`) nem `10880000`/`108F0000` (`1`/`3`) | **CONFIRMADA (causa raiz primária)** |

## 3. Evidências Detalhadas por Camada

### 3.1 Camada 1 — Barramentos `10860000.hsi2c` e `10890000.hsi2c`

- **Sensor principal `SAK2L4` (posição `0`, `10860000.hsi2c`, `i2c-0` / `0-0010`):**
  - `Recover GPIO pins` → `SDA line : LOW, SCL line : LOW`
  - `SCL line is still LOW!!!` / `SDA line is not recovered!!!`
  - `tx timeout` / `xfer message failed`
  - `sensor_cis_check_rev:274:fimc_is_sensor_read is fail, (ret -121)` (duas tentativas)
  - `fimc_is_sensor_s_input(0, 0):-11` → `fimc_is_ssx_video_s_input:488:fimc_is_sensor_s_input is fail(-11)` → `[MOD:SAK2L4] sensor_module_deinit`
  - Contador de hardware `rear_hwparam.I2CR_SEN` subiu `4 → 7 → 8` (com `I2CR_AF=0`).
- **Teleobjetiva `S5K3M3` + atuador `AK737x` (posição `2`, `108D0000.hsi2c` + `10890000.hsi2c`, `3-000f` / `ADDR 0x07003c00`):**
  - Leitura CIS em `108D0000.hsi2c` **funcionou**: `sensor_cis_check_rev : Sensor version. Rev. 0xA301`.
  - Inicialização do atuador em `10890000.hsi2c` **falhou**: `SDA line : LOW, SCL line : LOW`, `tx timeout`, `v4l2_actuator_call(init) is fail(-121)` → `fimc_is_sensor_s_input(2, 0):-121`.
  - Isso explica por que `rear3_hwparam.I2CR3_AF` subiu `4 → 6 → 7` enquanto `I2CR3_SEN` permaneceu `0`.
- **Observação sobre `10990000.hsi2c` (OIS MCU):** apresentou timeout apenas quando `/sys/devices/virtual/camera/ois/reset_check` foi lido com o módulo desligado; durante a inicialização da posição `2`, `fimc_is_ois_init_mcu gyro init data applied` ocorreu sem erro em `10990000`.
- **Linha do tempo EXIF (`DCIM/Camera`):**
  - `2026-12-07 16:37:35`: última foto confirmada em `4.32 mm` (`f/2.4`, `4032x1908`, `SAK2L4`).
  - `2026-12-14 22:31:07`: última foto confirmada em `6.00 mm` (`f/2.4`, `4032x1908`, teleobjetiva).
  - `2026-12-15 17:47:59`: primeiro tombstone `provider@4.0` identificado na janela (`tombstone_25`; o mais antigo arquivado no repo é `logs/tombstone_03.txt` de `2026-12-18 00:01:10`).
  - `2026-12-23 22:19:13` e `2026-12-24 04:19:21`: fotos capturadas normalmente em `3.30 mm` (`f/1.9`, `2944x2208`, frontal `S5K3J1`).

### 3.2 Camada 2 — `libexynoscamera3.so` (`ExynosCameraMCPipe::isThreadRunning()`)

Símbolo verificado com `readelf -sW` e disassembly Thumb-2 via `rizin -a arm -b 16` em `analysis/native-libraries/libexynoscamera3.so` (`BuildId: 9cec088e352b40a6829f11ed2d402d89`, SHA-256 `d909892099933de66707ea1ef1e273fcf9877da24a39094518088376680eb47a`):

- `_ZN7android18ExynosCameraMCPipe15isThreadRunningEv`: símbolo `0xd4b35` (Thumb), início `0xd4b34` (`file offset 0xd3b34`), tamanho `32` bytes:
  - `0xd4b34`: `push {r4, r5, r7, lr}`
  - `0xd4b36`: `movw r5, 0x25a0`
  - `0xd4b3a`: `mov r4, r0`
  - `0xd4b3c`: `ldr r0, [r0, r5]` → carrega `*(this + 0x25a0)` **sem checar `NULL`**
  - `0xd4b3e`: `blx ...` → chama `android::Thread::isRunning() const` (endereço de retorno **`0xd4b3f` = `isThreadRunning()+10`**)
  - `0xd4b42`: `cbz r0, 0xd4b48`
  - `0xd4b44`: `movs r0, 1; pop {r4, r5, r7, pc}`
  - `0xd4b48`: `adds r0, r4, r5`
  - `0xd4b4a`: `ldr r0, [r0, 4]` → carrega `*(this + 0x25a4)` **sem checar `NULL`**
  - `0xd4b4c`: `pop.w {r4, r5, r7, lr}`
  - `0xd4b50`: `b.w __ThumbV7PILongThunk__ZNK7android6Thread9isRunningEv`

**Correção forense incorporada da auditoria `CAMERA-QA-FORENSICS`:**
- Embora **ambos** `*(this + 0x25a0)` e `*(this + 0x25a4)` careçam de *null-check* (e `ExynosCameraPipe::isThreadRunning()` em `0xdc41e` também não teste `*(this + 0x1bc)`), o **ponto real de crash** em `tombstone_03`, `06`, `07`, `08`, `22` e `24` é **`#02 pc 000d4b3f (isThreadRunning()+10)`**, que desreferencia **`*(this + 0x25a0)`** — e **não** `*(this + 0x25a4)` (`0xd4b50`, `+28`).
- Como `this == NULL` ao entrar em `android::Thread::isRunning() const`, o acesso a `mLock` em `0x0 + 0xc` chama `pthread_mutex_lock(0xc)` e dispara `SIGSEGV (SEGV_MAPERR, fault addr 0xc)`.
- Em `tombstone_03`, `06`, `07`, `08`, a destruição parte de `ExynosCameraFrameFactoryPreviewDual::~ExynosCameraFrameFactoryPreviewDual()`; em `tombstone_22` e `24`, parte de `ExynosCameraFrameFactoryPreview::~ExynosCameraFrameFactoryPreview()`.
- Nota: os tombstones `28..31` (`2026-12-23 22:20`) foram `SIGABRT` gerados pelas primeiras tentativas da sonda `CamDiag` (`NoSuchMethodError` no `ActivityThread.getSystemContext()`), e **não** crashes do HAL. `tombstone_05` (`22:21`) foi crash real do HAL provocado por `CamDiag 0`.

### 3.3 Camada 3 — Roteamento em `SamsungCamera.apk`

- `DeviceFeature$1` associa `BACK_NORMAL_CAMERA_ID` à tag `SEC_FLOATING_FEATURE_CAMERA_CONFIG_CAMID_WIDE` (`0` em `/system/etc/floating_feature.xml`) e `BACK_WIDE_CAMERA_ID` à tag do `camera-feature.xml` (`50`).
- `ShootingModeMap.initializeBackCameraIdListMap()` (`linha 551`) carrega `const/16 v2, 0x14` (`20`) e usa `v2` quando `SUPPORT_SEAMLESS_ZOOM=true` (habilitado neste dispositivo).
- Quando `openCamera("20")` falha em `m_createSensorNode()` / `m_previewFrameFactory->create()`, `CamDeviceImpl` recebe `onError(4)` e `CameraErrorEventHandler.onError(-5)` fecha o aplicativo exibindo `"Erro na câmera."`.
- Como o usuário não tem caminho automático de fallback para a frontal (`1`) nem para a ultra-wide (`2`), o app inteiro parece quebrado na abertura padrão.

## 4. Relação entre o Erro Inicial e o Crash Final

A primeira falha causal é **sempre** o timeout `-121` nos barramentos I2C traseiros (`10860000.hsi2c` / `10890000.hsi2c`). O diálogo `"Erro na câmera."` e o `SIGSEGV` em `provider@4.0-service` são **consequências secundárias**: o HAL tenta destruir o `ExynosCameraMCPipe` parcialmente inicializado após a falha de `s_input`, encontra `*(this + 0x25a0) == NULL` e encerra o processo com `SIGSEGV`.

## 5. Limitações da Diagnóstico

- Os logs não distinguem de forma conclusiva entre defeito no(s) módulo(s) traseiro(s), mau contato/dano no cabo flex/conector FPC ou falha nas trilhas de alimentação/pull-up I2C da placa-mãe. Isso exige inspeção física em bancada.
- Não foi feito teste com firmware stock puro / kernel stock (o aparelho usa `Cruel Kernel 4.14.113`). Todavia, a evolução progressiva por datas no EXIF (principal até `2026-12-07`, tele até `2026-12-14`, `tombstone_03` em `2026-12-18`) e a falha elétrica `SDA=LOW, SCL=LOW` apontam fortemente para degradação física.
