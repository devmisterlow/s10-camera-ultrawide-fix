# Relatório Independente de Auditoria QA & Forense — Samsung Camera (`SM-G973F`)

**Auditor independente:** `CAMERA-QA-FORENSICS`  
**Data da auditoria:** `2026-12-24` (`04:21–04:26 -0300`)  
**Dispositivo:** Samsung Galaxy S10 (`SM-G973F`, `beyond1`, serial `<DEVICE_SERIAL>`) conectado a `<SERVIDOR_LOCAL>`  
**Diretório auditado:** `<REPO_ROOT>/`  
**Escopo operacional:** Somente leitura e testes não-destrutivos (sem reboot, sem alteração de `/system/priv-app/SamsungCamera/SamsungCamera.apk`, `/vendor/lib/libexynoscamera3.so`, SELinux, permissões, dados do app ou commits/merges Git).

---

## Resumo Executivo e Veredito Independente

1. **Causa raiz primária (CONFIRMADA de forma independente):** Falha física/elétrica nos barramentos I2C dos módulos traseiros principal e posição 2 (`10860000.hsi2c` / `SAK2L4` e `10890000.hsi2c` / atuador `AK737x`), ambos travados com `SDA line : LOW, SCL line : LOW` e sem recuperação por GPIO. **Não é defeito do APK `SamsungCamera.apk`.**
2. **Bug nativo secundário no HAL (CONFIRMADO com correção de precisão):** `/vendor/lib/libexynoscamera3.so` (`d9098920...`) possui ausência de *null-check* em **ambos** os ponteiros de thread lidos por `android::ExynosCameraMCPipe::isThreadRunning()` (`this + 0x25a0` e `this + 0x25a4`). **Correção ao enunciado da investigação:** nos tombstones `03`, `06`, `07`, `08`, `22` e `24`, o crash ocorre em `isThreadRunning()+10` (`0xd4b3f`), que corresponde à **primeira** chamada (`*(this + 0x25a0)`), e **não** à segunda (`*(this + 0x25a4)`, `+28`).
3. **Veredito sobre o patch Smali (`fix/camera-crash`, commit `b03dfc8`):** **APROVADO apenas como prova de conceito estática / experimento não implantável**, **REPROVADO para implantação em produção sem ajustes e validação em runtime**. O patch altera 1 constante (`0x14 -> 0x65`), mas reutiliza `v2` em 4 modos ativos (`PHOTO`, `VIDEO`, `NIGHT`, `MULTI_RECORDING`), deixa outros 12+ modos apontando para sensores quebrados (`0`/`23`/`202`), usa o ID oculto `50` (bloqueado para chamadores sem privilégio por `isHiddenCameraAvailable: false`) e **não pode ser validado em runtime** porque o APK reconstruído está assinado com `testkey` (`NOT SAMSUNG`).
4. **Risco operacional adicional detectado:** Armazenamento `/data` está **criticamente cheio (`99%–100%`, ~0.9–1.1 GB livres de 109 GB)** e `/system` (`/`): **`98%` (`163 MB` livres de 5.3 GB)**.

---

## 1. Ambiente Real do Dispositivo (Confirmado ao Vivo)

| Propriedade / Comando | Valor Real Observado |
|---|---|
| `adb devices -l` | `<DEVICE_SERIAL> device product:beyond1ltexx model:SM_G973F device:beyond1` |
| `ro.product.model` / `device` / `name` | `SM-G973F` / `beyond1` / `beyond1ltexx` |
| `ro.hardware` / `ro.board.platform` / `ro.soc.model` | `exynos9820` / `universal9820` / `Exynos 9820` |
| `ro.build.version.release` / `sdk` | **Android 12 (SDK 31)** |
| `ro.build.version.oneui` | **One UI 4.1 (`40100`)** |
| Android 16 / LineageOS 23? | **NÃO** — Nenhuma propriedade `ro.lineage.*` presente; firmware oficial Samsung `G973FXXUGHVJ5` |
| `ro.build.fingerprint` | `samsung/beyond1ltexx/beyond1:12/SP1A.210812.016/G973FXXUGHVJ5:user/release-keys` |
| `ro.build.version.security_patch` / `date` | `2022-10-01` / `Wed Oct 19 17:56:17 KST 2022` |
| Kernel (`uname -a`) | `Linux localhost 4.14.113-Cruel Kernel M SebastianSNRL v1.0 N + #1 SMP PREEMPT Fri Sep 15 21:43:26 UTC 2023 aarch64` (kernel customizado) |
| SELinux (`getenforce` / `policy_version`) | `Enforcing` / `SEPF_SM-G973F_12_0001` |
| Root Magisk (`magisk -v` / `-V`) | `26.3:MAGISK:R` (`26300`), `/system/bin/magisk`, `/system/bin/su` |
| Bootloader / Knox | `verifiedbootstate=orange`, `flash.locked=0`, `warranty_bit=1` |
| `df -h` `/data` (`/dev/block/sda31`) | `109G` total, `108G` usado, **`0.9G–1.1G` livres (`99%–100%`)** |
| `df -h` `/system` (`/dev/root`) | `5.3G` total, `5.2G` usado, **`163M` livres (`98%`)** |
| `df -h` `/vendor` (`/dev/block/sda26`) | `1.0G` total, `962M` usado, **`104M` livres (`91%`)** |
| `uptime` / `date` (na coleta) | `04:21:38 up 21:41` (`2026-12-24 04:21:38 -0300`) |

> **Histórico de boot (`persist.sys.boot.reason.history`):**
> - `reboot,userrequested,1798018807` → **`2026-12-23 06:40:07 -0300`** (`09:40:07 UTC`)
> - `shutdown,no_power,1797875663` → **`2026-12-21 14:54:23 -0300`**
>
> O dispositivo já passou por um reboot solicitado pelo usuário às `06:40` de `2026-12-23` (menos de 2 minutos após `tombstone_22`, às `06:38:41`), e a falha persistiu nos crashes subsequentes (`tombstone_24..27`, `06`, `07` e `08`).

---

## 2. Preservação e Integridade do APK Original

| Item | Dispositivo | Cópia / Arquivo Local | Status |
|---|---|---|---|
| Caminho | `/system/priv-app/SamsungCamera/SamsungCamera.apk` | `original/apk/SamsungCamera.apk` | OK |
| SHA-256 | `3a9578167e0f4a2b47301ea6171a57a166246f48f3839c46eecb732d011b937d` | `3a9578167e0f4a2b47301ea6171a57a166246f48f3839c46eecb732d011b937d` | **IDÊNTICO** |
| `original/hashes/device-sha256.txt` | `3a9578167e0f4a2b47301ea6171a57a166246f48f3839c46eecb732d011b937d` | Confere (`SamsungCamera.apk.prof`: `45a75f12...`) | **IDÊNTICO** |
| `original/hashes/pulled-sha256.txt` | `3a9578167e0f4a2b47301ea6171a57a166246f48f3839c46eecb732d011b937d` | Confere (`SamsungCamera.apk.prof`: `45a75f12...`) | **IDÊNTICO** |
| Permissões / Contexto | `644 root:root u:object_r:system_file:s0`, `41285017` bytes, mtime `2008-12-31 12:00:00` | — | **PRESERVADO** |
| `package` / `versionCode` / `versionName` | `com.sec.android.app.camera` / `1200185000` / `12.0.01.85` (`minSdk=31`, `targetSdk=31`) | `apktool.yml` coincide | **IDÊNTICO** |
| `pkgFlags` / `privateFlags` | `SYSTEM HAS_CODE ALLOW_CLEAR_USER_DATA LARGE_HEAP`, `PRIVILEGED` | — | OK |
| Assinatura original (`sig-original.txt`) | APK Signature Scheme v2 = `true` (v1/v3/v3.1/v4 = `false`), 1 signer | DN: `EMAILADDRESS=android.os@samsung.com, CN=Samsung Cert, OU=DMC, O=Samsung Corporation, L=Suwon City, ST=South Korea, C=KR` | **AUTÊNTICO** |
| Digest SHA-256 do certificado | `34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42` | Confere com `original/signatures/cert-info.txt` (`notBefore=Jun 22 2011`, `notAfter=Nov 7 2038`) | **CONFERE** |

*Limitação:* `apksigner` não estava disponível no `PATH` do servidor remoto `<SERVIDOR_LOCAL>` (presente apenas na estação local); os arquivos `sig-original.txt`, `sig-patched.txt`, `cert-info.txt` e o conteúdo `META-INF/` (`CERT.SF`/`CERT.RSA` no original vs `TESTKEY.SF`/`TESTKEY.RSA` no reconstruído) foram inspecionados e são consistentes.

---

## 3. Reprodução Independente do Erro e Diagnóstico de Sensores

### 3.1 Evolução dos contadores `hwparam` (evidência ao vivo)

| Módulo / Campo | `logs/samsung-camera-hwparam.txt` | Início desta auditoria (`04:21`/`04:24:40`) | Após reprodução traseira (`04:24:50`) | Após `CamDiag` IDs 1, 2, 3, 50 |
|---|---|---|---|---|
| `rear_hwparam` (`MVNIUXX090101`, `I2CR_SEN`) | `4` | `7` | **`8`** | `8` |
| `rear3_hwparam` (`MVNIUXX090101`, `I2CR3_AF`) | `4` | `6` | **`7`** | `7` |
| `rear2_hwparam` (`CVNIFXX001B02`, todos os campos) | `0` | `0` | `0` | `0` |
| `front_hwparam` (`CVNIGXX000B01`, todos os campos) | `0` | `0` | `0` | `0` |

### 3.2 Evidências de Kernel (`dmesg` ao vivo em `04:24:40–04:24:50` e `tests/camera/rear-i2c-20261224/dmesg.log`)

- **`10860000.hsi2c` (`SAK2L4`, posição `0`):**
  - `Recover GPIO pins` → `SDA line : LOW, SCL line : LOW`
  - `SCL line is still LOW!!!` / `SDA line is not recovered!!!`
  - `tx timeout` / `xfer message failed`
  - `sensor_cis_check_rev:274:fimc_is_sensor_read is fail, (ret -121)`
  - `fimc_is_sensor_s_input(0, 0):-11` → `fimc_is_ssx_video_s_input:488:fimc_is_sensor_s_input is fail(-11)` → `[MOD:SAK2L4] sensor_module_deinit`
- **`10890000.hsi2c` (posição `2`, atuador `AK737x`):**
  - **Detalhe forense preciso:** a leitura de revisão do sensor CIS **passou** (`sensor_cis_check_rev : Sensor version. Rev. 0xA301` em `[61096.858574]`), mas a inicialização do **atuador** falhou em `10890000.hsi2c`:
  - `Recover GPIO pins` → `SDA line : LOW, SCL line : LOW`
  - `SCL line is still LOW!!!` / `SDA line is not recovered!!!`
  - `tx timeout` / `xfer message failed`
  - `v4l2_actuator_call(init) is fail(-121)` → `fimc_is_sensor_s_input(2, 0):-121`
  - Isso explica exatamente por que `rear3_hwparam` incrementa `I2CR3_AF` (`4→6→7`) mantendo `I2CR3_SEN=0`, enquanto `rear_hwparam` incrementa `I2CR_SEN` (`4→7→8`) mantendo `I2CR_AF=0`.

*Nota sobre `docs/rca-hardware-i2c-20261224.md`:* o documento está fundamentalmente correto, mas vale explicitar que na posição `2` o CIS responde (`0xA301`) e o travamento I2C ocorre no atuador (`10890000.hsi2c` / `AK737x`).

### 3.3 Testes ao vivo executados nesta auditoria

1. **Traseira padrão (`am start -W -n com.sec.android.app.camera/.Camera`):**
   - `provider@4.0-service` antes: PID `27986`; tombstone mais recente antes: `tombstone_07`.
   - `logcat` registrou: `exynos_v4l2_s_input(fd:16, index:257) fail (-1)`, `[CAM(0)][PIPE_3AA] m_createSensorNode() fail`, `m_previewFrameFactory->create() failed`, `[CAM(2)][PIPE_3AA] m_createSensorNode() fail`, `CameraDeviceClient: notifyError: errorCode=3` e `errorCode=1`.
   - `provider@4.0-service` PID `27986` sofreu `SIGSEGV` (`SEGV_MAPERR`, `fault addr 0xc`, `ExynosCameraMCPipe::isThreadRunning()+10`, `0xd4b3f`) às `2026-12-24 04:24:50.566`, gerando **`/data/tombstones/tombstone_08`**, e reiniciou como PID `31393`.
   - *Observação honesta:* o comando `uiautomator dump` aos `~6s` capturou apenas a UI (`260`, `RETRATO`, `FOTO`, `VÍDEO`, `MAIS`) e o `HOME + force-stop` disparou aos `~9s` (`04:24:49.657`), logo antes do `notifyError` (`04:24:50.279`). A exibição explícita do diálogo **`Erro na câmera.`** está diretamente confirmada em `tests/camera/rear-i2c-20261224/logcat.log` (`04:20:36.189`: `CameraDialogManager: showCameraDialog - id:FINISH_ON_ERROR, message:Erro na câmera.`).
2. **Frontal (`AssistantActionActivity` + `--ez com.google.assistant.extra.USE_FRONT_CAMERA true`):**
   - Abriu `Camera ID: 1` (`S5K3J1`, `Cost: 51`, `Client Package Name: com.sec.android.app.camera`) com `latestPreviewTimestamp` presente (preview ativo).
   - Fechamento via `HOME + am force-stop`: `provider@4.0-service` manteve PID **`31393`**, **sem novo tombstone** (`tombstone_08` permaneceu o mais recente), zero `SIGSEGV`/`FATAL`/`Erro na câmera.`.
3. **Probe `tests/camera/camdiag.dex` (removido ao final):**
   - `ID 1` (`Facing=0`, `Focal=3.3`, `PhysIds=[]`): `OPENED OK`, `SESSION CONFIGURED OK`, `FRAME OK: 640x480`, `CLOSED`, `exit=0`, `provider_pid=31393`.
   - `ID 2` (`Facing=1`, `Focal=1.8`, `PhysIds=[]`, ultra-wide `S5K3P9`): `OPENED OK`, `SESSION CONFIGURED OK`, `FRAME OK: 640x480`, `CLOSED`, `exit=0`, `provider_pid=31393`.
   - `ID 3` (`Facing=0`, `Focal=3.3`, `PhysIds=[]`): `OPENED OK`, `SESSION CONFIGURED OK`, `FRAME OK: 640x480`, `CLOSED`, `exit=0`, `provider_pid=31393`.
   - **`ID 50` (extra, ACHADO CRÍTICO):** `Killed` (`exit=137`). O `logcat` revelou a causa exata:
     - `CameraService: isHiddenCameraAvailable: isHiddenCameraAvailable for this package : false`
     - `java.lang.IllegalArgumentException: Unknown camera ID 50 at CamDiag.main(CamDiag.java:47)`
     - (Não houve crash do HAL; `provider_pid` permaneceu `31393`.)
   - *Limpeza confirmada:* `rm -f /data/local/tmp/camdiag.dex` executado e verificado via `ls -la /data/local/tmp/`.
   - *Nota sobre tombstones antigos `28..31` (`2026-12-23 22:20`):* eram `SIGABRT` do próprio `CamDiag` por `ClassNotFoundException: CamDiag` (invocação anterior incorreta), não falhas do HAL.

### 3.4 Mapeamento de Camera IDs (`logs/dumpsys-media-camera.txt`)

| ID | Facing | Focal (mm) | Array | `physicalIds` |
|---|---|---|---|---|
| `0` | Back | `4.32` | `4032x3024` | — (principal `SAK2L4`, I2C travado) |
| `1` | Front | `3.30` | `3648x2736` | — (`S5K3J1`, OK) |
| `2` | Back | `1.80` | `4608x3456` | — (alias público da ultra-wide `S5K3P9`, OK) |
| `3` | Front | `3.30` | `3216x2208` | — (crop frontal, OK) |
| `20` | Back | `4.32` | `4032x3024` | `['0', '52', '50']` (lógica seamless zoom — falha) |
| `21` | Back | `6.00` | `4032x3024` | `['52', '0']` (lógica tele/wide — falha) |
| `23` | Back | `4.32` | `4032x3024` | `['0', '50']` (lógica portrait/live focus — falha) |
| `50` | Back | `1.80` | `4608x3456` | — (ID oculto da ultra-wide `S5K3P9`) |
| `52` | Back | `6.00` | `4032x3024` | — (teleobjetiva, atuador `AK737x` travado em `10890000.hsi2c`) |
| `91` | Front | `3.30` | `3648x2736` | — (não testado) |

---

## 4. Auditoria Independente do Bug Nativo em `/vendor/lib/libexynoscamera3.so`

### 4.1 Integridade do binário

- SHA-256 no aparelho (`su -c sha256sum /vendor/lib/libexynoscamera3.so`): **`d909892099933de66707ea1ef1e273fcf9877da24a39094518088376680eb47a`**
- SHA-256 em `analysis/native-libraries/libexynoscamera3.so`: **`d909892099933de66707ea1ef1e273fcf9877da24a39094518088376680eb47a`** (**IDÊNTICO**)
- Formato: `ELF 32-bit LSB shared object, ARM, EABI5, Android 31, BuildId=9cec088e352b40a6829f11ed2d402d89, stripped` (`1870260` bytes; `.text` `vaddr=0x0adf18`, `offset=0x0acf18`, **bias = `0x1000`**).
- Nota: `/vendor/lib64/libexynoscamera3.so` não existe (HAL de câmera é 32-bit).

### 4.2 Desmontagem de `android::ExynosCameraMCPipe::isThreadRunning()`

*Observação de ferramenta:* `rizin` não está instalado no servidor remoto nem localmente (a chamada via `rea`/`execute_rizin_command` retornou `ENOENT`). Os 32 bytes da função foram decodificados diretamente a partir do offset correto de arquivo (`0xd4b34 - 0x1000 = 0xd3b34`) e cruzados com `.dynsym`, `.rel.plt` e o veneer em `0x1a1a74`.

Símbolo: `_ZN7android18ExynosCameraMCPipe15isThreadRunningEv` (`0x000d4b35`, `32` bytes):

```text
0x0d4b34 (+0x00): b5b0       PUSH {r4, r5, r7, lr}
0x0d4b36 (+0x02): f242 55a0  MOVW r5, #0x25a0
0x0d4b3a (+0x06): 4604       MOV r4, r0                 ; r4 = this
0x0d4b3c (+0x08): 5940       LDR r0, [r0, r5]           ; r0 = *(this + 0x25a0)  [SEM NULL-CHECK!]
0x0d4b3e (+0x0a): f0cd e888  BLX 0x1a1c50               ; _ZNK7android6Thread9isRunningEv@plt (GOT 0x1a9518)
0x0d4b42 (+0x0e): b108       CBZ r0, 0xd4b48            ; se false, testa segundo ponteiro
0x0d4b44 (+0x10): 2001       MOVS r0, #1                ; return true
0x0d4b46 (+0x12): bdb0       POP {r4, r5, r7, pc}
0x0d4b48 (+0x14): 1960       ADDS r0, r4, r5            ; r0 = this + 0x25a0
0x0d4b4a (+0x16): 6840       LDR r0, [r0, #0x4]         ; r0 = *(this + 0x25a4)  [SEM NULL-CHECK!]
0x0d4b4c (+0x18): e8bd 40b0  POP.W {r4, r5, r7, lr}
0x0d4b50 (+0x1c): f0cc bf90  B.W 0x1a1a74               ; veneer -> 0x1a1c50 (Thread::isRunning() const)
```

Verificação do veneer `0x1a1a74`:
`MOVW r12, #0x1d0; MOVT r12, #0x0; ADD r12, pc (=0x1a1a80); BX r12` → `0x1a1c50` (GOT slot `0x1a9518` = `_ZNK7android6Thread9isRunningEv`).

**Achado de precisão importante:**
- **Verdadeiro:** tanto `*(this + 0x25a0)` quanto `*(this + 0x25a4)` não possuem *null-check* (e `ExynosCameraPipe::isThreadRunning()` em `0xdc41e` também não checa `*(this + 0x1bc)`). Quando `Thread::isRunning()` recebe `this == NULL`, acessa `mLock` em `0x0 + 0xc`, chamando `pthread_mutex_lock(0xc)` → `SIGSEGV SEGV_MAPERR`.
- **Correção:** nos tombstones `03` (`2026-12-18`), `22` (`2026-12-23 06:38:41`), `24` (`2026-12-23 22:15:13`), `06` (`2026-12-24 04:18:46`), `07` (`2026-12-24 04:20:41`) e `08` (`2026-12-24 04:24:50`), o frame `#02` é **`0x000d4b3f` (`isThreadRunning()+10`)**, ou seja, a instrução em `0xd4b3e` (`BLX 0x1a1c50`) que desreferencia **`*(this + 0x25a0)`** — e **não** `0xd4b50` (`+28`, `*(this + 0x25a4)`). Ambos os campos são inicializados em `m_preCreate()` (`0xd4e8a`, `0xd4e92`, `0xd4e9e` também acessa `0x25a8`) e destruídos em `~ExynosCameraMCPipe()` (`0xd23c8`, `0xd23d0`, `0xd23fe`).
- Em `tombstone_03`, `06`, `07`, `08`, a chamada vem de `ExynosCameraFrameFactoryPreviewDual::~ExynosCameraFrameFactoryPreviewDual()`; em `tombstone_22` e `24`, vem de `ExynosCameraFrameFactoryPreview::~ExynosCameraFrameFactoryPreview()`.

### 4.3 Timeline EXIF (`tests/reports/exif/*.hdr`)

Decodificado diretamente via parser TIFF/EXIF em Python:

| Arquivo | `DateTimeOriginal` | Distância focal (`35mm eq`) | Abertura | Resolução | Lente provável |
|---|---|---|---|---|---|
| `20261207_163734.jpg.hdr` | `2026:12:07 16:37:35` | `4.32 mm` (`26 mm`) | `f/2.4` | `4032x1908` | Traseira principal (`SAK2L4`) |
| `20261214_223107.jpg.hdr` | `2026:12:14 22:31:07` | `6.00 mm` (`52 mm`) | `f/2.4` | `4032x1908` | Traseira teleobjetiva |
| `20261223_221913.jpg.hdr` | `2026:12:23 22:19:13` | `3.30 mm` (`32 mm`) | `f/1.9` | `2944x2208` | Frontal (`S5K3J1`) |
| `20261224_041920.jpg.hdr` | `2026:12:24 04:19:21` | `3.30 mm` (`32 mm`) | `f/1.9` | `2944x2208` | Frontal (`S5K3J1`) |

Todos com `Make=samsung`, `Model=SM-G973F`, `SW=G973FXXUGHVJ5`. Coerente com a falha progressiva da traseira principal após `2026-12-07`, tele após `2026-12-14` e primeiro tombstone retido em `2026-12-18`.

---

## 5. Auditoria Independente do Patch Smali e do APK Reconstruído

### 5.1 Escopo exato do diff (`main..fix/camera-crash`)

`git diff main..fix/camera-crash` adiciona apenas:
- `build/SHA256SUMS.txt`
- `patches/smali/0001-fallback-rear-seamless-zoom-to-ultrawide.patch` (1 linha alterada em `ShootingModeMap.smali:551`):
  ```diff
  -    const/16 v2, 0x14
  +    const/16 v2, 0x65
  ```
Isso troca `20` (câmera lógica `['0', '52', '50']`) por `101` (`CameraId.getDeviceId(101)` → `IntegerTag.BACK_WIDE_CAMERA_ID`, que em `camera-feature.xml` vale **`50`**).

### 5.2 Análise crítica de efeitos colaterais de reutilizar `v2`

| Modo (`id` hex) | Nome (`initializeShootingModeIdMap`) | Usa `v2`? | Tag / Estado no `SM-G973F` | Impacto / Risco real |
|---|---|---|---|---|
| `0` (`0x00`) | `PHOTO` | **Sim** | `SUPPORT_SEAMLESS_ZOOM=true` | `lensType 0` vira `101` (`50`). **Risco:** perda de zoom contínuo/tele; UI de botões de lente e lógica de zoom que assumem câmera lógica `20` podem falhar ou se comportar mal. |
| `1` (`0x01`) | `VIDEO` | **Sim** | `SUPPORT_SEAMLESS_ZOOM=true` | `lensType 0` vira `101` (`50`). **Risco:** `BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_*` declara `seamless-zoom-support="true"`, HDR10+, 4K60 e VDIS para `20`; lente ultra-wide `50` é foco fixo e pode não suportar todos os modos/resoluções/estabilização. |
| `12` (`0x0c`) | `HYPER_LAPSE` | **Sim** | `SUPPORT_HYPER_LAPSE_SEAMLESS_ZOOM` (**ausente** em `camera-feature.xml`) | Provavelmente avalia `false` em runtime; se `false`, `lensType 0` continua em **`0` (quebrado)** e `lensType 1` já era `101`. Se `true`, ambos viram `101`. |
| `18` (`0x12`) | `NIGHT` | **Sim** | `SUPPORT_SEAMLESS_ZOOM=true` | `lensType 0` vira `101` (`50`). **Risco:** pipeline `super_night`/`hifills` e foco fixo em baixa luz não testados em `50`. |
| `33` (`0x21`) | `MULTI_RECORDING` | **Sim** | `SUPPORT_SEAMLESS_ZOOM=true` | **Risco ALTO:** modo multi-gravação espera câmera lógica multi-sensor (`20` com `['0','52','50']`); passar sensor físico único `50` tende a falhar na configuração de sessão ou causar crash. |
| `3` (`0x03`) | `PRO` | Não | `SUPPORT_BACK_WIDE_PRO=true` | **Não corrigido:** abre em `0` (quebrado); `lensType 1` é `101`. |
| `5` (`0x05`) | `PANORAMA` | Não | — | **Não corrigido:** abre em `0` (quebrado); `lensType 1` é `101`. |
| `11` (`0x0b`) | `SLOW_MOTION` | Não | — | **Não corrigido:** `0` (quebrado). |
| `13` (`0x0d`) | `FOOD` | Não | — | **Não corrigido:** `0` (quebrado). |
| `28` (`0x1c`) | `LIVE_FOCUS` (Portrait) | Não | `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT=true` | **Não corrigido:** usa `23` (`['0', '50']`) → abre `0` (quebrado). |
| `29` (`0x1d`) | `SUPER_SLOW_MOTION` | Não | — | **Não corrigido:** `0` (quebrado). |
| `32` (`0x20`) | `LIVE_FOCUS_VIDEO` | Não | `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT_VIDEO` ausente | **Não corrigido:** `0` (ou `23` se true) → quebrado. |
| `34` (`0x22`) | `SINGLE_TAKE_PHOTO` | Não | — | **Não corrigido:** `0` (quebrado). |
| `36` (`0x24`) | `PRO_VIDEO` | Não | `SUPPORT_BACK_WIDE_PRO=true` | **Não corrigido:** abre em `0` (quebrado). |
| `37` (`0x25`) | `SINGLE_TAKE_VIDEO` | Não | — | **Não corrigido:** `0` (quebrado). |
| `38` (`0x26`) | `AR_DOODLE` | Não | — | **Não corrigido:** `0` (quebrado). |
| `39` (`0x27`) | `DUAL_RECORDING` | Não | — | **Não corrigido:** usa `202` (`0xca` → `[0, 1]`). |
| `40` (`0x28`) | `QR` | Não | — | **Não corrigido:** `0` (quebrado). |
| `200–203` | `CameraId.MULTI_CAMERA_ID_LIST_MAP` | Não | — | **Não corrigido:** `200=[20,1]`, `201=[1,20]`, `202=[0,1]`, `203=[1,0]`. |

**Risco crítico adicional — ID oculto `50` + assinatura não-Samsung:**
- A ultra-wide foi testada via alias público `2` (`CamDiag`), **nunca** via ID `50` dentro do `SamsungCamera.apk`.
- Quando testamos `CamDiag 50`, o `CameraService` retornou **`isHiddenCameraAvailable for this package : false`** e lançou `IllegalArgumentException: Unknown camera ID 50`.
- Logo, mesmo que o APK reconstruído fosse instalado, a re-assinatura com `testkey` (`93b82739...`) em vez da chave Samsung (`34df0e7a...`) pode bloquear o acesso ao ID `50` e às permissões privilegiadas (`INTERACT_ACROSS_USERS_FULL`, `WRITE_SECURE_SETTINGS`, etc.).

### 5.3 Hashes, integridade do build, segurança e Git

- `build/SHA256SUMS.txt` **CONFERE 100%** com os arquivos em `build/`:
  - `SamsungCamera-patched-unsigned.apk`: `e6b639c2950258e1c8f894d8e9749b9e7b43ee9b8905be983fe9df0ef1868183`
  - `SamsungCamera-patched-testkey.apk`: `21cfab0165e470236f26ed9d05998762701e404e118382ad38e6337bdf26cfdf`
- `tests/static/sig-patched.txt`: `v3=true`, `v2=false`, DN `CN=Camera Forensics Test Build (NOT SAMSUNG), O=Local QA, C=BR`, SHA-256 `93b8273965e5ce39d3b13eb3f1d8159d01112b4fbcd4178247c27014e058a831`.
- **Comparação ZIP independente (`original` vs `patched-testkey`):**
  - Entradas: `3336` vs `3336`.
  - Bibliotecas nativas `.so`: `21` vs `21`, **`0` alteradas** (idênticas).
  - **Ressalva de rebuild (`apktool 3.0.3`):** além da 1 linha em `ShootingModeMap.smali`, o rebuild alterou **todos os 3 DEX** (`classes.dex`, `classes2.dex`, `classes3.dex`), `resources.arsc`, o binário `AndroidManifest.xml`, `132` outros XMLs e des-ofuscou `3089` caminhos de recursos (ex.: `res/1b.webp` → `res/mipmap-mdpi/tw30_icon_camera.webp`, visível em `tests/static/badging-diff.txt`).
  - *Nota:* `tests/static/integrity-comparison.txt` reporta corretamente os 3 DEX alterados e as 21 libs idênticas, mas omite a renomeação dos `3089` recursos e alteração binária do `AndroidManifest.xml`/`resources.arsc`.
- **Verificações de segurança/assinatura/licença:** nenhuma verificação de segurança, assinatura ou licença foi removida ou contornada pelo patch (diff contém exclusivamente `const/16 v2, 0x14` → `0x65`).
- **Higiene Git / credenciais:** `git ls-files` e `git grep` não encontraram arquivos `.jks`/`.keystore`/`.pem`/`.key`, chaves privadas nem senhas/tokens versionados. `.gitignore` exclui corretamente `*.apk`, `*.jks`, `*.keystore`, `*.pem`, `*.key`, logs brutos e `.hdr`. Existem diretórios/arquivos forenses **não rastreados** (`analysis/`, `docs/`, `logs/`, `original/apk/`, `original/signatures/CERT.RSA`, `original/signatures/apk-cert.txt`, `tests/`).

---

## 6. Auditoria dos Testes Obrigatórios (1 a 9)

| Teste / Escopo | Evidência Auditada | Classificação | Ressalvas Objetivas |
|---|---|---|---|
| **1–3. Reprodução traseira / diagnóstico / integridade original** | `logs/camera-crash-repro-1.log`, `tests/camera/rear-i2c-20261224/`, `tombstone_03/06/07/08/22/24`, `original/hashes/*`, teste ao vivo | **APROVADO** (diagnóstico) / **REPROVADO** (câmera traseira `0`/`20`/`21`/`23`/`52`) | Causa raiz física I2C confirmada com precisão. |
| **4. Alternância entre câmeras** (`tests/camera/test4-alternation.txt`) | 2 rodadas de `CamDiag` em `1`, `2`, `3` (confirmadas ao vivo nesta auditoria) | **PARCIAL / APROVADO apenas para `1`, `2`, `3`** | **Não testou** `0`, `20`, `21`, `23`, `52` (falham) nem `50` (`Unknown camera ID 50` em `CamDiag`), nem alternância dentro da UI do `SamsungCamera.apk`. |
| **5. Ciclo de vida / captura frontal** (`tests/runtime/test5-test7-results.txt`) | 3 ciclos de `AssistantActionActivity` (`USE_FRONT_CAMERA=true`), captura `20261224_041920.jpg` (`98→99`), `HOME`, switch Settings, lock screen | **PARCIAL (somente frontal no APK original)** | `provider_pid=23566` ficou estável nos 3 ciclos. **Atenção:** `camera_pid` mudou em cada ciclo (`24664→26245→26609`), `TOTAL PSS` subiu `131.7 MB → 164.5 MB → 166.5 MB` e threads `59 → 91 → 91`. Não executado no APK patched. |
| **6. Auditoria de permissões** (`tests/permissions/test6-permissions-audit.txt`) | `dumpsys package` + `appops` (APK original) | **APROVADO (APK original)** / **NÃO EXECUTADO (APK patched)** | `CAMERA` e `RECORD_AUDIO` `granted=true` (`foreground`), localização `false`, `WRITE_MEDIA_*` `deny` (normal em scoped storage Android 12). Não audita permissões privilegiadas pós-reassinatura (`testkey`). |
| **7. Estabilidade prolongada / memória** (`tests/runtime/test5-test7-results.txt`) | Apenas 3 ciclos curtos na frontal (`front-lifecycle-stability.log`, 22 MB) | **PARCIAL / INSUFICIENTE para soak test** | Estabilidade comprovada apenas na frontal em 3 ciclos curtos; nenhum teste de estresse longo, gravação de vídeo ou APK patched. |
| **8. Validação em runtime do APK reconstruído / patch** | `build/SamsungCamera-patched-testkey.apk` (nunca instalado) | **NÃO EXECUTADO** | Bloqueado pela assinatura `testkey` (`NOT SAMSUNG`) e risco do ID oculto `50`. |
| **9. Auditoria de logs** (`tests/runtime/test9-log-audit.txt`) | Contagem em `front-lifecycle-stability.log` | **REPROVADO (contém erros residuais relevantes)** | Embora `FATAL EXCEPTION=0`, `SIGSEGV/SIGABRT=0` e `ANR=0` no recorte do log, há **`Erro na camera count: 5`**, **`49` ocorrências de `E CameraDeviceClient: notifyError`** (`29+11+9`), **`143×4` `E jsqz_hal: [!!ERR!!]`**, `30×2` `ExynosCameraBufferManager: Invalid values. planeCount 0`, `7` timeouts em `PIPE_VRA` e `5` `dummyNode`. |

---

## 7. Recomendações Técnicas (Não Executadas)

1. **Reparo físico (solução definitiva):** inspecionar/substituir módulo traseiro principal (`SAK2L4`), módulo/atuador posição 2 (`10890000.hsi2c` / `AK737x`), conector flex ou trilhas de alimentação/pull-up I2C na placa (logs não distinguem módulo vs flex vs placa).
2. **Alívio de espaço em `/data`:** liberar espaço urgentemente (`99%–100%` cheio pode causar instabilidade geral, falhas de gravação e corrupção de estado do sistema).
3. **Se um workaround de software for realmente buscado:** não depender apenas do ID oculto `50` nem reutilizar `v2` globalmente sem tratar `MULTI_RECORDING (33)`, `VIDEO (1)`, `NIGHT (18)`, `PRO (3)`, `LIVE_FOCUS (28/32)` e `DUAL_RECORDING (39)` — e validar explicitamente o comportamento de `isHiddenCameraAvailable` em qualquer APK re-assinado. Alternativamente, usar apps de câmera de terceiros que permitam selecionar o ID público **`2`** (`S5K3P9` ultra-wide) e **`1`** (`S5K3J1` frontal) sem modificar `/system`.
4. **Correção do HAL (fora do escopo do APK):** somente a Samsung/firmware poderia adicionar *null-check* em `ExynosCameraMCPipe::isThreadRunning()` para `*(this + 0x25a0)` e `*(this + 0x25a4)` (e em `ExynosCameraPipe::isThreadRunning()` para `*(this + 0x1bc)`).
5. **Higiene do repositório:** decidir se os artefatos forenses não rastreados (e não-sensíveis) serão versionados ou mantidos fora do Git, e atualizar `docs/rca-hardware-i2c-20261224.md` com o detalhe de `0x25a0` (`isThreadRunning()+10`) e `0xA301` na posição `2`.
