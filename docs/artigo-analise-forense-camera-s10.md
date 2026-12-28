<div align="center">

<img src="images/artigo-banner.jpg" alt="Forensic Case Study — Exynos 9820 • I2C • HAL3 • Magisk" width="100%" />

# Estudo de Caso Forense: Diagnosticando e Corrigindo `"Erro na câmera."` e Crash de Vídeo 60fps no Samsung Galaxy S10 (`SM-G973F`)

**Da linha `SDA/SCL LOW` no barramento `exynos5-hsi2c` até um módulo Magisk reprodutível, testado e 100% reversível — sem modificar `/system`, `/vendor` nem a assinatura do `SamsungCamera.apk`.**

*Autor: `devmisterlow` • Plataforma: `Exynos 9820` (`beyond1`) • Android 12 / One UI 4.1 (`G973FXXUGHVJ5`) • Metodologia: Investigação Forense + XP + Trunk-Based Development*

</div>

---

## Sumário

1. [Contexto e Objetivo](#1-contexto-e-objetivo)
2. [Diagrama de Casos de Uso (PlantUML)](#2-diagrama-de-casos-de-uso-plantuml)
3. [Metodologia Forense e Fontes Consultadas](#3-metodologia-forense-e-fontes-consultadas)
4. [Fase 1 — Reconhecimento do Ambiente Real e Preservação](#4-fase-1--reconhecimento-do-ambiente-real-e-preservação)
5. [Fase 2 — Reprodução e Leitura Cirúrgica dos Logs](#5-fase-2--reprodução-e-leitura-cirúrgica-dos-logs)
6. [Como Deduzimos a Causa Raiz (Kernel vs. HAL vs. APK)](#6-como-deduzimos-a-causa-raiz-kernel-vs-hal-vs-apk)
7. [Por que "Fingir `return 0`" Não Funciona](#7-por-que-fingir-return-0-não-funciona)
8. [Fase 3 — Descoberta do Redirecionamento Limpo no Smali](#8-fase-3--descoberta-do-redirecionamento-limpo-no-smali)
9. [Fase 4 — Erros Encontrados na Construção do Módulo (`v1.0.0` → `v1.1.0`)](#9-fase-4--erros-encontrados-na-construção-do-módulo-v100--v110)
10. [Diagrama de Sequência Completo (Do Início ao Resultado Esperado)](#10-diagrama-de-sequência-completo-do-início-ao-resultado-esperado)
11. [Scripts, Código do Módulo e Testes Automatizados](#11-scripts-código-do-módulo-e-testes-automatizados)
12. [Matriz Completa de Testes Reais e Evidências EXIF](#12-matriz-completa-de-testes-reais-e-evidências-exif)
13. [Reteste Pós-Reboot da Câmera Principal (`ID 0`)](#13-reteste-pós-reboot-da-câmera-principal-id-0)
14. [Conclusões, Limitações e Lições Aprendidas](#14-conclusões-limitações-e-lições-aprendidas)
15. [Referências Técnicas](#15-referências-técnicas)
16. [Apêndice — Checklist Reproduzível de Diagnóstico](#apêndice--checklist-reproduzível-de-diagnóstico)

---

## 1. Contexto e Objetivo

Ao abrir o aplicativo original **Samsung Câmera** (`com.sec.android.app.camera` `12.0.01.85`) em um **Samsung Galaxy S10 (`SM-G973F`)**, o aparelho exibia o diálogo `"Erro na câmera."` e encerrava o aplicativo. Como o aparelho possui **acesso root via Magisk**, o objetivo da investigação foi:

1. **Identificar a causa real do erro** com base exclusiva em evidência verificada no dispositivo (sem suposições).
2. **Testar quais sensores ainda funcionavam** fisicamente.
3. **Corrigir o problema mantendo o aplicativo original Samsung**, sem criar apps alternativos e sem alterar `/system`, `/vendor` ou quebrar a assinatura oficial do APK.
4. **Empacotar a solução em um módulo Magisk flashável, reprodutível e 100% reversível**, coberto por testes automatizados (XP) e integrado em **Trunk-Based Development**.

Uma primeira lição surgiu já nos primeiros segundos: **a hipótese inicial mencionava Android 16 / LineageOS 23**, mas `getprop` revelou imediatamente que o ambiente real era **Android 12 (SDK 31), One UI 4.1 (`G973FXXUGHVJ5`), `Cruel Kernel 4.14.113`, Magisk `26.3`, SELinux `Enforcing`**. *Regra de ouro forense: nunca confie na descrição inicial do problema antes de consultar o próprio sistema.*

---

## 2. Diagrama de Casos de Uso (PlantUML)

O diagrama abaixo resume todos os atores e casos de uso do projeto — desde a reprodução do erro até a instalação, uso diário e reversão do módulo Magisk (fonte: [`forensics-use-case.puml`](diagrams/forensics-use-case.puml)).

<p align="center">
  <img src="diagrams/forensics-use-case.svg" alt="Diagrama de Casos de Uso — Diagnóstico Forense e Solução Magisk" width="100%" />
</p>

---

## 3. Metodologia Forense e Fontes Consultadas

Para não "chutar" causas nem aplicar correções cegas, toda conclusão foi cruzada entre **múltiplas fontes primárias independentes**:

| Camada | Fonte / Ferramenta Consultada | O que ela revelou |
|---|---|---|
| **Kernel / Elétrica (I2C)** | `dmesg` (`exynos5-hsi2c`, `fimc-is`), `/proc/interrupts` | Estado físico das linhas `SDA`/`SCL`, `tx timeout`, erros `errno` (`-121`, `-11`, `-22`, `-110`) e atividade de interrupções. |
| **Hardware / Calibração Samsung** | `/sys/class/camera/{rear,front}/*_hwparam`, `*_camtype`, `*_sensorid`, `supported_cameraIds` | Contadores persistentes de falha I2C/MIPI por módulo (`I2CR_SEN`, `I2CR3_AF`, `rear2_hwparam`, `front_hwparam`) e IDs de EEPROM (`CAMIR*_ID`). |
| **Crashes Nativos** | `/data/tombstones/tombstone_*` (`debuggerd`) | `SIGSEGV` (`fault addr 0xc` em `libexynoscamera3.so`) e `SIGABRT` (`ASSERT(m_transitState)`). |
| **Serviços Android / HAL3** | `dumpsys media.camera`, `service list`, `ps -ef`, `logcat` | Lista de câmeras (4 públicas + 6 ocultas), `Active Camera Clients`, capacidades estáticas (`ID 50`), erros `VIDIOC_S_FMT` e `WatchDog`. |
| **Aplicativo Samsung (DEX/Smali)** | `apktool`, `dexdump`, leitura direta de `ShootingModeMap.smali`, `CameraId.smali`, `DeviceFeature.smali`, `ZoomLensListAdapter.smali`, `Resolution.smali` | Como os IDs lógicos viram IDs físicos, por que `ZoomLensListAdapter` quebrou e quais códigos inteiros representam cada resolução de vídeo (`83`, `42`, `13`...). |
| **Sistema Magisk** | `/data/adb/modules/`, `/data/adb/magisk/util_functions.sh`, `magisk --install-module` | Como o Magic Mount funciona (inclusive sem Zygisk), versão `MAGISK_VER_CODE` e fluxo exato de `install_module()` + `customize.sh`. |
| **Interface e Evidência Visual** | `uiautomator dump`, `adb shell input tap`, EXIF binário JPEG | Coordenadas exatas de botões, diálogos bloqueando cliques, confirmação de que `UHD_60`/`FHD_60` sumiram do menu e distância focal real de cada foto capturada (`1.80 mm` vs `3.30 mm`). |
| **Referência POSIX / Linux / Android** | Códigos padrão `errno.h`, ABI AOSP Camera2/HAL3, convenções `topjohnwu/Magisk` | Significado exato de `-121` (`EREMOTEIO`), `-22` (`EINVAL`), `-110` (`ETIMEDOUT`), `-11` (`EAGAIN`), `-38` (`ENOSYS`/wrapper HAL) e formato obrigatório de ZIP flashável (`#MAGISK`). |

---

## 4. Fase 1 — Reconhecimento do Ambiente Real e Preservação

O primeiro passo foi consultar o aparelho em modo **somente leitura**, garantindo que nada fosse alterado antes de entender o cenário:

```bash
# Identificação do aparelho, root e SELinux
adb shell "getprop ro.product.model; getprop ro.build.version.release; \
  getprop ro.build.fingerprint; getprop ro.boot.verifiedbootstate; getenforce; id; su -c id"

# Módulos Magisk instalados (checando quais estavam realmente ativos)
adb shell "su -c 'which magisk; ls -la /data/adb /data/adb/modules /data/adb/service.d'"

# Processos e serviços de câmera em execução
adb shell "ps -ef | grep -iE 'cam|media|vendor' | grep -v grep"
adb shell "service list | grep -iE 'cam|media'"

# Integridade do APK e do XML de configuração + espaço em disco
adb shell "su -c 'df -h /data /system /vendor /cache; \
  sha256sum /system/cameradata/camera-feature.xml /system/priv-app/SamsungCamera/SamsungCamera.apk'"
```

### Três descobertas críticas logo no início
1. **Todos os módulos Magisk antigos (exceto `busybox-ndk`) tinham arquivo `disable`:** portanto, `playintegrityfix`, `zygisksu`, `zygisk_lsposed`, `tricky_store` etc. **não** estavam causando o erro.
2. **Partição `/data` em ~`100%` (`~876 MB` livres de `109 GB`):** risco operacional real para gravação de vídeos longos e para o `installd` (exigiu cuidado para apagar imediatamente todo arquivo temporário de teste).
3. **`SamsungCamera.apk` e `camera-feature.xml` eram 100% originais** (`3a957816...` e `cf208336...`).

> **Armadilha real aprendida na coleta:** executar `cat /sys/class/camera/*/*` com curinga (`*`) fez o shell travar em arquivos sysfs que tentam acessar hardware de calibração em tempo real (`rear3_tilt`, `rear_awb_master`). *Regra prática:* sempre liste primeiro com `ls` e leia **apenas** os nós específicos pelo nome (`rear_hwparam`, `rear2_hwparam`, `rear3_hwparam`, `front_hwparam`, `supported_cameraIds`).

---

## 5. Fase 2 — Reprodução e Leitura Cirúrgica dos Logs

Com o baseline registrado, limpamos o `logcat` e reproduzimos a abertura normal do aplicativo:

```bash
adb logcat -c
adb shell am force-stop com.sec.android.app.camera
adb shell am start -n com.sec.android.app.camera/.Camera
sleep 5

# Coleta direcionada
adb logcat -d | grep -iE "camera|exynos|i2c|fatal|sigsegv|tombstone|error|exception" | tail -n 120
adb shell "su -c \"dmesg | grep -iE 'hsi2c|i2c|fimc|sak2l4|s5k3m3|ak737|sensor_cis|ois' | tail -n 80\""
adb shell "su -c 'cat /sys/class/camera/rear/rear_hwparam; echo; \
  cat /sys/class/camera/rear/rear2_hwparam; echo; \
  cat /sys/class/camera/rear/rear3_hwparam; echo; \
  cat /sys/class/camera/front/front_hwparam'"
```

### Evidência real capturada no `dmesg`
```text
[  781.814688] [@]fimc_is_sensor_s_input[2044]enable cis i2c client. position = 0
[  782.086551] exynos5-hsi2c 10890000.hsi2c: Recover GPIO pins
[  782.086640] exynos5-hsi2c 10890000.hsi2c: SDA line : LOW, SCL line : LOW
[  782.590476] exynos5-hsi2c 10890000.hsi2c: SCL line is still LOW!!!
[  782.592666] exynos5-hsi2c 10890000.hsi2c: SDA line is not recovered!!!
[  782.592754] exynos5-hsi2c 10890000.hsi2c: tx timeout
[  782.592871] [@]fimc_is_i2c_read: i2c_master_send failed(-121), try 1
...
[  796.039238] exynos5-hsi2c 10860000.hsi2c: SDA line : LOW, SCL line : LOW
[  796.538847] exynos5-hsi2c 10860000.hsi2c: SCL line is still LOW!!!
[  796.542225] exynos5-hsi2c 10860000.hsi2c: SDA line is not recovered!!!
[  796.542578] exynos5-hsi2c 10860000.hsi2c: tx timeout
```

### Evidência real capturada no `logcat`
```text
ExynosCameraMCPipe: [CAM(0)][PIPE_3AA]-(m_createSensorNode[4030]): setInput(sensorIds : 257) [unique sensorId : 0]
ExynosCameraNode:   [CAM(0)][FLITE]-(m_setInput[1192]): exynos_v4l2_s_input(fd:16, index:257) fail (-1)
ExynosCameraMCPipe: [CAM(0)][PIPE_3AA]-(m_createSensorNode[4039]): setInput(sensorIds : -1 fail, ret(-38)
```

### Evidência real no `tombstone_31`
```text
Cmdline: /vendor/bin/hw/vendor.samsung.hardware.camera.provider@4.0-service
signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0xc
Cause: null pointer dereference
backtrace:
  #00 /apex/com.android.runtime/lib/bionic/libc.so (pthread_mutex_lock+6)
  #01 /apex/com.android.vndk.v31/lib/libutils.so (android::Thread::isRunning() const+10)
  #02 /vendor/lib/libexynoscamera3.so (android::ExynosCameraMCPipe::isThreadRunning()+10)
  #03 /vendor/lib/libexynoscamera3.so (android::ExynosCameraMCPipe::destroy()+66)
  #04 /vendor/lib/libexynoscamera3.so (android::ExynosCameraFrameFactoryBase::destroy()+70)
  #05 /vendor/lib/libexynoscamera3.so (android::ExynosCameraFrameFactoryPreviewDual::~ExynosCameraFrameFactoryPreviewDual()+18)
```

---

## 6. Como Deduzimos a Causa Raiz (Kernel vs. HAL vs. APK)

Muitas análises param no primeiro erro visual (`"Erro na câmera."`) ou no primeiro `SIGSEGV`. Veja como cada linha do log nos levou a separar **três camadas distintas**:

<p align="center">
  <img src="diagrams/component-architecture.svg" alt="Arquitetura Real da Pilha de Câmera — SM-G973F" width="100%" />
</p>

1. **Por que sabíamos que era falha elétrica I2C (e não permissão ou APK)?**
   - Em I2C saudável, `SDA` e `SCL` ficam em nível lógico **`HIGH`** em repouso (puxadas por resistores *pull-up*).
   - Quando o driver `exynos5-hsi2c` executa `Recover GPIO pins` (tenta pulsar o clock para liberar um escravo travado) e imprime **`SDA line : LOW, SCL line : LOW`** → **`SCL line is still LOW!!!`** → **`SDA line is not recovered!!!`**, significa que **as próprias linhas elétricas não conseguem subir para `HIGH`**.
   - Esse estado é impossível de ser causado por permissão do Android, AppOps ou configuração de APK.
   - O retorno **`-121` (`EREMOTEIO`)** confirma falha física na comunicação com o escravo I2C.
   - A persistência entre reboots descartou travamento transitório de processo.
2. **Por que `rear_hwparam` e `rear3_hwparam` confirmaram o isolamento físico?**
   - Os barramentos dos módulos traseiro principal (`10860000.hsi2c` → `I2CR_SEN` subiu `0 → 1`) e atuador tele (`10890000.hsi2c` → `I2CR3_AF` havia subido `4 → 6 → 7` na coleta inicial) falhavam.
   - Enquanto isso, **`rear2_hwparam` (ultra-wide `S5K3P9`, `ID 50`/`2`)** e **`front_hwparam` (frontal `S5K3J1`, `ID 1`/`3`)** permaneceram **totalmente zerados** — e `/sys/class/camera/rear/rear2_sensorid` retornou `33` e `front_sensorid` retornou `38`.
3. **Por que sabíamos que o `SIGSEGV` em `fault addr 0xc` era efeito secundário (bug de teardown do HAL)?**
   - `0xc` (12 bytes) é exatamente o deslocamento típico do `pthread_mutex_t mLock` dentro de `android::Thread` em 32 bits (`ABI: arm`).
   - Quando `isThreadRunning()` passa um ponteiro nulo `*(this + 0x25a0)` para `android::Thread::isRunning()`, `pthread_mutex_lock(&this->mLock)` tenta travar o endereço `0x0 + 0xc = 0xc` → `SIGSEGV (SEGV_MAPERR)`.
   - Isso **só** acontece porque `~ExynosCameraFrameFactoryPreviewDual()` está destruindo um pipe que nunca chegou a ser criado após a falha de `exynos_v4l2_s_input`.

<p align="center">
  <img src="diagrams/camera-crash-sequence.svg" alt="Sequência de Crash no HAL Exynos" width="100%" />
</p>

> **Outro detalhe de diagnóstico valioso:** ao tentar reiniciar `vendor.samsung.hardware.camera.provider@4.0-service` com `killall -9`, o processo virou zumbi **`Z<`** (`[provider@4.0-se]`), impedindo o novo `cameraserver` de registrar `media.camera`. O `dmesg` revelou o motivo: uma thread do kernel ainda estava presa em `sensor_cis_wait_streamoff` dentro de `10860000.hsi2c`, em sono ininterruptível (**D-state**). A única forma limpa de liberar o kernel foi `adb reboot`.

---

## 7. Por que "Fingir `return 0`" Não Funciona

Uma pergunta natural é: *"e se editássemos o kernel ou o HAL para sempre retornar `true`/`0` como se a câmera estivesse OK?"*

- **No driver do kernel (`exynos5-hsi2c` / `fimc-is`):** retornar `0` não envia nenhum comando elétrico ao sensor com `SDA/SCL` em `LOW`. Nenhum frame chega pelo barramento MIPI CSI → tela preta → `FrameProcessorBase` estoura `-110 (ETIMEDOUT)` → `WatchDog` → `SIGABRT` ou thread presa em D-state (derrubando também as câmeras saudáveis `1` e `50`). Ignorar falhas de leitura de EEPROM/calibração ainda pode entregar dados zerados ao firmware ISP (`fimc_is_lib.bin`), arriscando *kernel panic*.
- **No HAL (`libexynoscamera3.so`):** fingir sucesso em `m_setInput`/`initPipes` causa exatamente o mesmo timeout sem frames. *(Diferente disso, corrigir o **null-check** em `isThreadRunning()` apenas evitaria o `SIGSEGV` secundário, sem fazer a câmera `0` gerar imagem.)*
- **A solução correta** não mente para o hardware: ela **redireciona na camada lógica** para os sensores saudáveis (`50` e `1`/`3`) e anuncia apenas capacidades que eles realmente suportam.

---

## 8. Fase 3 — Descoberta do Redirecionamento Limpo no Smali

Antes de pensar em modificar `SamsungCamera.apk` (o que quebraria a assinatura Samsung `34df0e7a...` e perderia acesso ao ID oculto `50`!), investigamos o próprio código Smali decodificado com `apktool`:

```bash
grep -rnE "BACK_NORMAL_CAMERA_ID|BACK_WIDE_CAMERA_ID|BACK_TELE_CAMERA_ID|SUPPORT_SEAMLESS_ZOOM" \
  analysis/apktool/SamsungCamera/smali*/com/sec/android/app/camera/
```

O achado decisivo estava em **duas classes**:

1. **`ShootingModeMap.initializeBackCameraIdListMap()`:**
   ```smali
   sget-object v1, Lcom/samsung/android/camera/feature/BooleanTag;->SUPPORT_SEAMLESS_ZOOM:Lcom/samsung/android/camera/feature/BooleanTag;
   invoke-static {v1}, Lcom/samsung/android/camera/feature/Feature;->get(Lcom/samsung/android/camera/feature/BooleanTag;)Z
   move-result v1
   const/16 v2, 0x14      # 20 (lógico: 0 + 52 + 50)
   const/4 v3, 0x0        # enum lógico 0
   if-eqz v1, :cond_0
   move v1, v2
   goto :goto_0
   :cond_0
   move v1, v3
   :goto_0
   invoke-virtual {v0, v3, v1}, Landroid/util/SparseIntArray;->put(II)V
   ```
   Ou seja: com `SUPPORT_SEAMLESS_ZOOM=false`, o app usa o **enum `0`** em vez do ID lógico `20`.

2. **`CameraId.getDeviceId(int cameraId)`:**
   ```smali
   :cond_3    # case 0:
   sget-object p0, Lcom/samsung/android/camera/feature/IntegerTag;->BACK_NORMAL_CAMERA_ID:Lcom/samsung/android/camera/feature/IntegerTag;
   invoke-static {p0}, Lcom/samsung/android/camera/feature/Feature;->get(Lcom/samsung/android/camera/feature/IntegerTag;)I
   move-result p0
   return p0
   ```
   **Ouro puro!** Bastava definir `SUPPORT_SEAMLESS_ZOOM=false` e `BACK_NORMAL_CAMERA_ID=50` em `/system/cameradata/camera-feature.xml` via **Magisk Magic Mount** — preservando 100% da assinatura oficial Samsung e zero alteração em `/system`!

<p align="center">
  <img src="diagrams/camera-fallback-sequence.svg" alt="Sequência de Fallback para Ultra-wide" width="100%" />
</p>

---

## 9. Fase 4 — Erros Encontrados na Construção do Módulo (`v1.0.0` → `v1.1.0`)

Nenhuma engenharia real acerta tudo na primeira tentativa. Veja exatamente os **4 bugs reais** encontrados durante os testes no aparelho e como cada um foi diagnosticado e corrigido:

### Erro A — `ZoomLensListAdapter` crashando ao abrir a traseira (`v1.0.0`)
Com `BACK_NORMAL_CAMERA_ID=50` e `BACK_WIDE_CAMERA_ID=50` simultâneos, a lente `50` abriu e entregou frames (`fcount = 3, 4, 5`), **mas a UI do app fechou com**:

```text
FATAL EXCEPTION: main
java.lang.IllegalArgumentException: lower must be less than or equal to upper
  at android.util.Range.<init>(Range.java:60)
  at com.sec.android.app.camera.layer.keyscreen.zoom.ZoomLensListAdapter.isSelectedChild(ZoomLensListAdapter.java:258)
```

- **Dedução:** como `BACK_WIDE_CAMERA_ID` não era `-1`, `mItemList` montou mais de um botão de lente com valores duplicados/invertidos. O `isSelectedChild()` cria `new Range(item[i], item[i+1] - 1)` — com dois itens iguais, `lower > upper`.
- **Correção:** `BACK_WIDE_CAMERA_ID=-1`, `BACK_TELE_CAMERA_ID=-1`, `SUPPORT_BACK_DUAL_PORTRAIT=false`, `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT=false` e `SUPPORT_BACK_WIDE_PRO=false`.
- **Resultado:** `ZoomLensListAdapter: onBindViewHolder : position=0, getItemCount()=1, isSelected=true`.

### Erro B — `sed -i` sobre bind-mount troca o inode
Ao editar o XML do módulo com `sed -i` esperando refletir imediatamente em `/system/cameradata/camera-feature.xml`, os hashes divergiram (`46c0ae64...` vs `28a054d8...`).
- **Motivo:** `sed -i` cria um **novo arquivo (novo inode)** e renomeia por cima, mas o bind-mount do kernel continua apontando para o **inode antigo**.
- **Correção:** gravar por cima do inode (`cp` / `cat >`) ou executar `umount` + `mount -o bind` via `su -mm` (no namespace global de montagem).

### Erro C — Crash ao gravar vídeo em 60fps (`tombstone_03..07`)
Após o primeiro sucesso em foto, o app travou ao gravar vídeo. O `tombstone_07` mostrou:

```text
signal 6 (SIGABRT), code -1 (SI_QUEUE)
Abort message: 'ASSERT(m_transitState):Failed to wait Other state. curState 3 newState 5'
  #03 libexynoscamera3.so (ExynosCamera::m_transitState+578)
  #04 libexynoscamera3.so (ExynosCamera::flush+228)
```

E a trilha exata no `logcat` revelou a causa raiz — **não era hardware**:

```text
RecordingSessionController: buildMediaRecorderProfile - resolution [3840x2160], effect processor [false]
MediaRecorderJNI: setVideoFrameRate(60)
VicomVendorConfig: Can not support format(w(3840), h(2160), fps(60)) in solution(1)
...
ExynosCameraMCPipe: [CAM(4)][PIPE_3AA]-(m_setPipeInfo[3053]): m_setNodeInfo(W:32, H:64, buffer count:8) fail(Node:FLITE), ret(-38)
libexynosv4l2: failed to ioctl: VIDIOC_S_FMT (22 - Invalid argument)
ExynosCameraSec: [CAM(4)][Back_3]-(m_frameFactoryStartThreadFunc[763]): Failed to initPipes. ret -38
Camera2-FrameProcessorBase: Error waiting for new frames: Connection timed out (-110)
Camera3-Device: WatchDog...
```

- **Dedução:** o `shared_prefs` do app estava salvo em `back_camcorder_resolution=83` (`3840x2160 @ 60fps`). O sensor `S5K3P9` (`ID 50`) não tem modo `60fps` no `fimc-is`, fazendo o HAL cair em um tamanho dummy/inválido **`W:32, H:64`**, rejeitado pelo V4L2 com `EINVAL (22)`. Testamos `1920x1080 @ 60fps` (`42`) e o mesmo erro ocorreu!
- **Como descobrimos os códigos inteiros (`83`, `42`, `13`...):** inspecionando diretamente `Resolution.smali` (`const-string "RESOLUTION_..."` + `const/16` do ID passado ao construtor `<init>`).

<p align="center">
  <img src="diagrams/video-60fps-crash-sequence.svg" alt="Diagnóstico da falha de vídeo 60fps na ultra-wide" width="100%" />
</p>

### Erro D — `DimController.restoreDim` driblava o XML
Mesmo depois de definir `BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_*_60FPS value="false"`, um teste de **frontal → traseira** revelou:

```text
DimController: restoreDim : BACK_CAMCORDER_RESOLUTION, dimCount=0, restored value=42
MediaRecorderJNI: setVideoFrameRate(60)
libexynosv4l2: failed to ioctl: VIDIOC_S_FMT (22 - Invalid argument)
```

- **Correção definitiva (`v1.1.0`):** além de desativar as 4 tags `*_60FPS`, `super-vdis`, `seamless-zoom-support`, `hdr10` e `SUPPORT_HYPER_LAPSE_SUPER_STEADY`, adicionamos sanitização automática no `customize.sh` para converter `83`/`42`/`122`/`125` → `13` (`1080p30`) em `com.sec.android.app.camera_preferences.xml` preservando dono (`u0_a103`) e contexto SELinux (`u:object_r:app_data_file:s0`).

---

## 10. Diagrama de Sequência Completo (Do Início ao Resultado Esperado)

Toda a jornada técnica consolidada em um único diagrama PlantUML (fonte: [`forensics-end-to-end-sequence.puml`](diagrams/forensics-end-to-end-sequence.puml)):

<p align="center">
  <img src="diagrams/forensics-end-to-end-sequence.svg" alt="Sequência completa do erro inicial ao resultado esperado" width="100%" />
</p>

---

## 11. Scripts, Código do Módulo e Testes Automatizados

Seguindo práticas **XP** (*Once and Only Once*, *Simple Design* e testes de regressão automatizados), o repositório usa **`patches/resources/camera-feature.ultrawide.xml` como fonte única da verdade**:

- **Diff exato aplicado ao XML:** [`patches/resources/camera-feature.ultrawide.patch`](../patches/resources/camera-feature.ultrawide.patch)
- **Instalador Magisk (`magisk-module/customize.sh`):**
  ```sh
  # Sanitiza apenas códigos 60fps inválidos (83/42/122/125 -> 13 / 1080p30)
  # gravando no MESMO inode para preservar u0_a103 e u:object_r:app_data_file:s0
  if [ -f "$PREFS" ]; then
    if grep -qE 'name="back_camcorder(_wide|_pro)?_resolution">(83|42|122|125)<' "$PREFS" 2>/dev/null; then
      TMP_PREFS="${TMPDIR:-/data/local/tmp}/cam_prefs.sanitized"
      sed -E 's/(name="back_camcorder(_wide|_pro)?_resolution">)(83|42|122|125)</\113</g' "$PREFS" > "$TMP_PREFS" \
        && cat "$TMP_PREFS" > "$PREFS"
      rm -f "$TMP_PREFS"
    fi
  fi
  ```
- **Builder determinístico ([`scripts/build-magisk-module.py`](../scripts/build-magisk-module.py)):** empacota usando `zipfile` da biblioteca padrão Python com `date_time` fixo (`2026-12-27 00:00:00`), `create_system = 3` (Unix), permissões exatas `0755` (`update-binary`) e `0644` (`camera-feature.xml`, `module.prop`), garantindo builds **byte-a-byte idênticos** e gerando `build/SHA256SUMS.txt`.
- **Contorno temporário sem módulo ([`scripts/ultrawide-workaround.sh`](../scripts/ultrawide-workaround.sh)):** permite `status|apply|revert` via bind-mount em `/data/local/tmp` (desaparece ao reiniciar).
- **Suíte de testes offline ([`tests/unit/test_magisk_module.py`](../tests/unit/test_magisk_module.py)):** 8 testes `unittest` em `0.007–0.008s` protegendo contra regressões de hash, diff mínimo, `BACK_NORMAL_CAMERA_ID != BACK_WIDE_CAMERA_ID`, `*_60FPS`/`super-vdis`/`hdr10` desativados, campos do `module.prop`, sanitização no `customize.sh`, sintaxe `sh -n`/`bash -n` e determinismo/CRC do ZIP.

### Antes vs. Depois Visual
<p align="center">
  <img src="images/before-after-flow.svg" alt="Comparativo Antes vs Depois do módulo Magisk" width="100%" />
</p>

---

## 12. Matriz Completa de Testes Reais e Evidências EXIF

Todos os testes abaixo foram executados no `SM-G973F` real (`provider` monitorado por PID antes, durante e depois):

### Fotos (EXIF extraído diretamente dos headers TIFF/JPEG)

| Câmera | Arquivo de Teste | Tamanho | Dimensões | Distância Focal | Abertura |
|---|---|---|---|---|---|
| Traseira ultra-wide (`ID 50`, `S5K3P9`) | `20261227_150209.jpg` | `3.317.944 B` | `4032x3024` | `1.80 mm` (`13 mm` eq) | `f/2.2` |
| Frontal (`ID 1`, `S5K3J1`) | `20261227_150215.jpg` | `1.455.529 B` | `2944x2208` | `3.30 mm` (`32 mm` eq) | `f/1.9` |

### Vídeos

| Resolução / FPS | Código | Resultado | Evidência |
|---|---|---|---|
| Traseira `3840x2160 @ 60fps` | `83` | ❌ **FAIL** *(bloqueado em `v1.1.0`)* | `W:32, H:64`, `VIDIOC_S_FMT EINVAL`, `SIGABRT` (`tombstone_03..07`) |
| Traseira `1920x1080 @ 60fps` | `42` | ❌ **FAIL** *(bloqueado em `v1.1.0`)* | `VIDIOC_S_FMT EINVAL`, `Failed to initPipes. ret -38` |
| Traseira `3840x2160 @ 30fps` | `40` | ✅ **PASS** | `14 MB`, `provider` estável |
| Traseira `2288x1080 @ 30fps` | `92` | ✅ **PASS** | `4.7 MB`, `provider` estável |
| Traseira `1920x1080 @ 30fps` | `13` | ✅ **PASS** | `4.1 MB` + `4.8 MB` pós-troca, `provider` estável |
| Traseira `1440x1440 @ 30fps` | `52` | ✅ **PASS** | `4.1 MB`, `provider` estável |
| Traseira `1280x720 @ 30fps` | `14` | ✅ **PASS** | `2.7 MB`, `provider` estável |
| Frontal `1920x1080 @ 30fps` | `13` | ✅ **PASS** | `onInfo 901(0 → 2005 ms)`, `provider` estável |

### Menu UI, fallback e instalação Magisk
- **Menu "Tamanho do vídeo" na traseira (`ID 50`):** exibe apenas `UHD_30`, `FHD_30` e `HD_30` (zero opções 60fps).
- **Fallback `83` (`4K60`) → `1080p30`:** gravou `5.7 MB` sem derrubar o `provider`.
- **Instalação real via `magisk --install-module`:** sanitizou `83` → `13` preservando `u0_a103` e `u:object_r:app_data_file:s0`, e estruturou `modules_update/camera_ultrawide_fix` com `u:object_r:system_file:s0` e SHA-256 `875b68d3...`.
- **Todos os vídeos temporários de teste foram removidos** logo após cada medição para preservar espaço em `/data`.

---

## 13. Reteste Pós-Reboot da Câmera Principal (`ID 0`)

Após o reboot para limpar o `provider` em D-state, uma observação chamou atenção: `CAMIR_ID` e `CAMIR3_ID` mudaram de `"MIR_ERR"` para `"MVNIUXX090101"`. Para não assumir nada sem prova, retestamos diretamente o **`ID 0`** mantendo o módulo `v1.1.0` intacto:

```bash
adb shell "CLASSPATH=/data/local/tmp/camdiag.dex timeout 18 app_process / CamDiag 0 8"
```

Resultado imediato:
```text
OPENED OK: 0
STREAM EX: CAMERA_ERROR (3): endConfigure:704: Camera 0: Error configuring streams: Function not implemented (-38)
dmesg: exynos5-hsi2c 10860000.hsi2c: SDA line : LOW, SCL line : LOW
dmesg: sensor_cis_check_rev:274:fimc_is_sensor_read is fail, (ret -121)
dmesg: fimc_is_sensor_s_input(0, 0):-11
rear_hwparam: I2CR_SEN 0 -> 1
```

**Conclusão:** apenas a EEPROM (`10890000.hsi2c`) respondeu de forma intermitente após o reboot; o barramento do sensor principal (`10860000.hsi2c`, `SAK2L4`) permaneceu travado em `LOW`. Isso confirma que o módulo `camera_ultrawide_fix` (`v1.1.0`) continua sendo a solução de software correta e estável.

---

## 14. Conclusões, Limitações e Lições Aprendidas

- **Não existe "paliativo mágico" no kernel:** quando `SDA`/`SCL` ficam presos em `LOW`, nenhuma linha de software ressuscita o sensor físico.
- **Sempre procure camadas de configuração oficiais antes de patchear binários:** descobrir `BACK_NORMAL_CAMERA_ID` em `CameraId.smali` economizou um patch de APK que perderia a assinatura Samsung e o acesso ao ID oculto `50`.
- **Contornos precisam de testes ponta a ponta reais:** o patch `v1.0.0` parecia ótimo no papel, mas só o teste real revelou o crash em `ZoomLensListAdapter`, o inode preso no `sed -i`, o `SIGABRT` em vídeo `60fps` e o `DimController.restoreDim`.
- **Higiene de privacidade desde o início:** antes de publicar no GitHub, foram removidos endereços IP internos, usuário, hostname, caminhos locais e número de série ADB — e o repositório público nasceu com **histórico limpo (commit raiz único)** para que nenhum dado pessoal existisse nem em commits antigos.
- **Limitações atuais:** a lente ultra-wide (`50`) é foco fixo (`1.80 mm`, `f/2.2`); modos secundários com IDs fixos fora de `BACK_NORMAL_CAMERA_ID` (ex.: Retrato traseiro/`23`, Câmera lenta/`0`) podem falhar; para descartar 100% qualquer influência do `Cruel Kernel 4.14.113`, recomenda-se testar uma única vez em kernel stock antes do reparo físico.

---

## 15. Referências Técnicas

- **AOSP Camera2 / HAL3:** ciclo de vida `configureStreams`, `flush`, `Camera3-Device` WatchDog e retorno `ERROR_CAMERA_DEVICE (4)`.
- **Linux Kernel (`errno.h` / V4L2 / I2C):** `-121` (`EREMOTEIO`), `-22` (`EINVAL`), `-110` (`ETIMEDOUT`), `-11` (`EAGAIN`), recuperação GPIO em `exynos5-hsi2c`.
- **Magisk Documentation (`topjohnwu/Magisk`):** estrutura de módulos modernos (`update-binary`, `#MAGISK`, `customize.sh`, `install_module()`, Magic Mount e contextos SELinux `u:object_r:system_file:s0`).
- **Artefatos do próprio aparelho analisados:** `/sys/class/camera/*`, `/vendor/lib/libexynoscamera3.so`, `/system/priv-app/SamsungCamera/SamsungCamera.apk`, `/system/cameradata/camera-feature.xml` e `/data/adb/magisk/util_functions.sh`.
- **Ferramentas utilizadas:** `adb`, `dmesg`, `logcat`, `dumpsys`, `uiautomator`, `apktool`, `dexdump`, `readelf`, `python3` (`unittest`, `zipfile`, `xml.etree.ElementTree`, parser EXIF TIFF), `PlantUML` (`forensics-use-case.puml`, `forensics-end-to-end-sequence.puml`, `video-60fps-crash-sequence.puml`).

---

## Apêndice — Checklist Reproduzível de Diagnóstico

```bash
# 1. Confirmar ambiente real e espaço livre em /data
adb shell "getprop ro.product.model; getprop ro.build.fingerprint; getenforce; df -h /data"

# 2. Ler apenas nós seguros de hardware (evite curinga /* em /sys/class/camera/)
adb shell "su -c 'for f in /sys/class/camera/rear/rear_hwparam /sys/class/camera/rear/rear2_hwparam /sys/class/camera/rear/rear3_hwparam /sys/class/camera/front/front_hwparam; do echo === \$f ===; cat \$f; echo; done'"

# 3. Reproduzir falha e filtrar sinais-chave no dmesg e logcat
adb logcat -c
adb shell am force-stop com.sec.android.app.camera
adb shell am start -n com.sec.android.app.camera/.Camera
sleep 5
adb shell "su -c \"dmesg | grep -iE 'sda line|scl line|tx timeout|sensor_cis|VIDIOC_S_FMT' | tail -n 30\""
adb logcat -d | grep -iE "exynos_v4l2_s_input|m_setPipeInfo|ASSERT|SIGSEGV|SIGABRT|ZoomLensListAdapter|CameraError" | tail -n 30

# 4. Inspecionar tombstones mais recentes
adb shell "su -c 'ls -lt /data/tombstones | head -n 6'"
```
