# Validação, Testes Executados e Comparação Antes/Depois

Todos os resultados abaixo refletem exclusivamente testes reais executados no `SM-G973F` (`<DEVICE_SERIAL>`) e verificações estáticas dos artefatos. Nenhum resultado foi simulado ou extrapolado.

## 1. Resumo dos Testes Obrigatórios (1 a 9)

| Teste | Escopo executado | Evidência | Status | Ressalvas |
|---|---|---|---|---|
| **1. Inicialização** | Abertura padrão (`com.sec.android.app.camera/.Camera`) e abertura frontal (`AssistantActionActivity`) | `logs/camera-crash-repro-1.log`, `tests/camera/rear-i2c-20261224/` | **REPROVADO** (traseira) / **APROVADO** (frontal) | Traseira padrão exibe `"Erro na câmera."` (`-5`) e gera `SIGSEGV` no HAL. |
| **2. Câmera traseira** | `CamDiag 0` (principal `SAK2L4`), `ID 20` (lógico), `CamDiag 2` (ultra-wide `S5K3P9`), `CamDiag 50` | `tests/camera/rear-i2c-20261224/`, auditoria QA | **REPROVADO** (`0`/`20`/`52`) / **APROVADO** (`2` via Camera2) | `0` e `52` falham no I2C (`-121`); `50` é oculto sem privilégio (`Unknown camera ID 50`). |
| **3. Câmera frontal** | `ID 1` (preview `279 ms`, fotos `20261223_221913.jpg` e `20261224_041920.jpg`), `ID 3` (crop) | `tests/runtime/test5-test7-results.txt`, `tests/reports/exif/*.hdr` | **APROVADO** | `2944x2208`, `3.30 mm`, `f/1.9`, `jpg_count 98 → 99`. |
| **4. Alternância** | 2 rodadas de `CamDiag` em `1 → 2 → 3 → 1 → 2 → 3` | `tests/camera/test4-alternation.txt` | **PARCIAL** (`6/6 PASS` em `1, 2, 3`) | Não inclui `0`/`20`/`21`/`23`/`52` (falham) nem `50` (oculto), nem alternância dentro da UI do APK. |
| **5. Ciclo de vida** | 3 ciclos frios na frontal (`1`) no APK original: foto, `HOME`/resume (`114 ms`), Settings switch (`100 ms`), bloqueio/desbloqueio de tela | `tests/runtime/test5-test7-results.txt` | **PARCIAL** (somente frontal no APK original) | `provider_pid=23566` estável e `tombstone_count=64`. `camera_pid` mudou entre ciclos (`24664→26245→26609`), `TOTAL PSS` `131760→164477→166543 KB`, `RSS` `282216→296432→298864 KB`, threads `59→91→91`. |
| **6. Permissões** | Auditoria somente leitura `dumpsys package` + `appops` (sem revogar permissões no sistema) | `tests/permissions/test6-permissions-audit.txt`, `logs/appops-camera.txt` | **APROVADO** (APK original, somente leitura) | `CAMERA`, `RECORD_AUDIO`, `READ/WRITE_EXTERNAL_STORAGE`, `BLUETOOTH_CONNECT` = `granted=true`; `ACCESS_FINE/COARSE_LOCATION` = `false`; AppOps `CAMERA/RECORD_AUDIO: foreground`. Teste de revogação/solicitação e permissões pós-reassinatura **NÃO EXECUTADO**. |
| **7. Estabilidade** | 3 ciclos curtos na frontal (`1`) | `tests/runtime/test5-test7-results.txt` | **PARCIAL / INSUFICIENTE** | Não substitui *soak test* longo nem cobre vídeo ou APK patched. |
| **8. Regressão / APK patched** | Comparação estática completa (`integrity-comparison.txt`, `dex-method-equivalence.txt`, `badging-diff.txt`); runtime **não executado** | `tests/static/*` | **APROVADO** (estático) / **NÃO EXECUTADO** (runtime) | Runtime bloqueado por assinatura `testkey` (`NOT SAMSUNG`) e ausência de autorização para alterar `/system`. |
| **9. Logs** | Auditoria de `tests/runtime/front-lifecycle-stability.log` + filtro temporal `>= 04:19:10` | `tests/runtime/test9-log-audit.txt` | **REPROVADO (bruto) / PARCIAL (janela frontal)** | `FATAL EXCEPTION=0`, `SIGSEGV/SIGABRT=0`, `ANR=0`. As `5` ocorrências de `am_crash: Erro na câmera.(-5)` ocorreram **antes** do teste frontal (`22:13:26`, `22:15:24`, `22:15:51`, `22:16:09`, `04:16:56`), sendo **`0`** na janela frontal. Permanecem avisos residuais (abaixo). |

## 2. Classificação dos Avisos Residuais (Teste 9)

- `143×4` `E jsqz_hal: [!!ERR!!]`: fallback quando `/dev/jsqz` retorna acesso negado na frontal; não causa crash.
- `30×2` `E ExynosCameraBufferManager: Invalid values. planeCount 0 batchSize 1`: aviso do buffer de captura stall na frontal.
- `49` `E CameraDeviceClient: notifyError` (`29+11+9` nos PIDs `24664`, `26245`, `26609`): quedas transitórias de frame em startup/pause (`errorCode=3/4/5`).
- `7` `wait timeout` em `PIPE_VRA` / `m_previewStreamVRAPipeThreadFunc`: timeouts não fatais durante fechamento/transição de preview.
- `5–6` `W NodeFactory: creating dummyNode`: comportamento esperado de nodes opcionais sem hardware/feature correspondente.

## 3. Verificação Estática do APK PoC (`tests/static/*`)

- **Contagem ZIP:** `3336` entradas no original e `3336` no reconstruído (`integrity-comparison.txt`).
- **Bibliotecas nativas:** `21/21` arquivos `lib/arm64-v8a/*.so` com SHA-256 **100% idêntico**.
- **`aapt2 dump badging` (`badging-diff.txt`):** nenhuma mudança em `package`, `versionCode`, `versionName`, `sdkVersion`, permissões, activities ou bibliotecas; apenas nomes não-minificados de recursos (`res/1b.webp` → `res/mipmap-mdpi/tw30_icon_camera.webp`).
- **Equivalência DEX normalizada (`dex-method-equivalence.txt`, `dexdump -d`):** os hashes brutos de `classes*.dex` mudam apenas por reordenação de pools do Smali `3.0.3`. Comparando método a método após normalização:
  - `classes.dex`: `50.565 / 50.565` idênticos (`changed=0`)
  - `classes2.dex`: `44.875 / 44.875`, **`changed=1`** (`ShootingModeMap.initializeBackCameraIdListMap:()V`: `const/16 v2, #int 20` → `const/16 v2, #int 101`)
  - `classes3.dex`: `1.673 / 1.673` idênticos (`changed=0`)
  - **Total: `97.113` métodos comparados, `TOTAL_METHODS_DIFF=1`**.
- **Alinhamento:** `zipalign -c 4` = **`OK`**.

## 4. Comparação Antes e Depois (Seção 14)

| Critério | APK original (`3a957816...`) | APK PoC (`21cfab01...`, **NÃO implantado**) |
|---|---|---|
| **Inicialização** | Traseira padrão: **FALHA** (`"Erro na câmera." -5`); Frontal via `AssistantActionActivity`: **OK** (`167–296 ms`) | **NÃO EXECUTADO** em runtime (bloqueado por assinatura `testkey`) |
| **Câmera traseira** | `ID 0`/`20`/`52`: **FALHA** (I2C `-121`); `ID 2` (`CamDiag`): **OK** | **NÃO EXECUTADO** em runtime (`0` e `52` continuam fisicamente inoperantes; PoC aponta `v2` para ID oculto `50`) |
| **Câmera frontal** | **APROVADO** (`ID 1` e `3` OK, preview `279 ms`) | **NÃO EXECUTADO** em runtime (bytecode frontal inalterado: `changed=0`) |
| **Captura** | Frontal: **APROVADO** (`20261224_041920.jpg`, `1.269.225 B`); Traseira `0`/`20`: **FALHA** | **NÃO EXECUTADO** em runtime |
| **Alternância** | `CamDiag` `1→2→3→1→2→3`: **6/6 PASS**; UI traseira: **FALHA** | **NÃO EXECUTADO** em runtime |
| **Ciclo de vida** | Frontal (3 ciclos): **PARCIAL / OK** (`provider_pid` estável); Traseira: **FALHA** | **NÃO EXECUTADO** em runtime |
| **Estabilidade** | Frontal (3 ciclos curtos): **PARCIAL** (`tombstone_count=64` estável); Traseira: **REPROVADO** | **NÃO EXECUTADO** em runtime |
| **Crash** | Traseira: `am_crash (-5)` + `SIGSEGV` em `provider@4.0-service` (`isThreadRunning()+10`); Frontal: `0` na janela | **NÃO EXECUTADO** em runtime (risco alto em `MULTI_RECORDING (33)` na análise estática) |
| **Assinatura** | Samsung v2 (`34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42`) | Local `testkey` v3 (`93b8273965e5ce39d3b13eb3f1d8159d01112b4fbcd4178247c27014e058a831`) — **INCOMPATÍVEL** com `/system` |
| **Integridade** | `3336` entradas, `21/21` `.so`, hash validado dispositivo = local | `3336` entradas, `21/21` `.so` idênticos, `zipalign OK`, **1/97.113** métodos alterado |

## 5. Validação do Módulo Magisk `camera_ultrawide_fix` (2026-12-27)

### 5.1 Reprodução pré-correção
- `hwparam` inicial: `CAMIR_ID="MIR_ERR"`, `CAMIR3_ID="MIR_ERR"`, `CAMIR2_ID="CVNIFXX001B02"`, `CAMIF_ID="CVNIGXX000B01"`.
- Abertura padrão (`com.sec.android.app.camera/.Camera`) falhou novamente com `SDA line : LOW, SCL line : LOW`, `tx timeout`, `exynos_v4l2_s_input(fd:16, index:257) fail (-1)` -> `ret(-38)` em `10860000.hsi2c` e `10890000.hsi2c` (`I2CR_SEN` foi de `0` → `1`).
- `tombstone_31` (`2026-12-27 14:35:35`): mesmo `SIGSEGV` em `vendor.samsung.hardware.camera.provider@4.0-service` (`fault addr 0xc`, `ExynosCameraMCPipe::isThreadRunning()+10`).

### 5.2 Regressão encontrada e corrigida no contorno inicial (`5f939d0`)
- Ao alternar para a traseira com `BACK_NORMAL_CAMERA_ID=50` e `BACK_WIDE_CAMERA_ID=50` simultaneamente, o app encerrou com:
  `java.lang.IllegalArgumentException: lower must be less than or equal to upper` em `ZoomLensListAdapter.isSelectedChild(ZoomLensListAdapter.java:258)`.
- Alterar `BACK_WIDE_CAMERA_ID=-1` (além de `SUPPORT_BACK_DUAL_PORTRAIT=false`, `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT=false` e `SUPPORT_BACK_WIDE_PRO=false`) corrigiu o crash (`ZoomLensListAdapter: getItemCount()=1, isSelected=true`).
- Nota operacional: usar `sed -i` sobre arquivo montado por bind-mount troca o inode e exige remontagem ou reboot; o arquivo final foi validado após remontagem com SHA-256 `46c0ae64ef15855d88132fc136adc6f212512bd7ae05534e74f0e4f1da6b0312`.

### 5.3 Testes automatizados offline (`tests/unit/test_magisk_module.py`)
- `python3 -m unittest discover -s tests/unit -v`: **7/7 OK (`0.007s`)**:
  - hashes originais e corrigidos conferidos;
  - apenas as 7 tags esperadas diferem do XML original;
  - guarda de regressão garantindo `BACK_NORMAL_CAMERA_ID != BACK_WIDE_CAMERA_ID`;
  - campos obrigatórios de `module.prop` e hashes em `customize.sh`;
  - sintaxe válida (`sh -n` e `bash -n`);
  - build ZIP byte-a-byte determinístico, CRC íntegro (`testzip() == None`), entradas obrigatórias e permissões `0755`/`0644`.

### 5.4 Testes reais no `SM-G973F` (pós-correção e reboot)

| Teste | Resultado | Evidência |
|---|---|---|
| Abertura normal (`FOTO`) | **PASS** | `Active Camera Clients: Camera ID: 50` (`openCamera : cameraId = 0, deviceId = 50`, `ZoomLensListAdapter: getItemCount()=1`) |
| Captura traseira (`ID 50`) | **PASS** | `20261227_150209.jpg` (`3.317.944 B`), EXIF `4032x3024`, `1.80 mm` (`13 mm` eq), `f/2.2` |
| Troca para frontal (`ID 1`) | **PASS** | `Active Camera Clients: Camera ID: 1` (`getItemCount()=2, isSelected=true`) |
| Captura frontal (`ID 1`) | **PASS** | `20261227_150215.jpg` (`1.455.529 B`), EXIF `2944x2208`, `3.30 mm` (`32 mm` eq), `f/1.9` |
| Retorno à traseira (`ID 50`) | **PASS** | `Active Camera Clients: Camera ID: 50` (`getItemCount()=1, isSelected=true`) |
| Modo `VÍDEO` (`VIDEO_CAMERA`) | **PASS** | `Active Camera Clients: Camera ID: 50`, sem crash |
| `hwparam` e `dmesg` pós-boot | **PASS** | Todos os contadores de erro em `0`; `0` erros `hsi2c`/`tx timeout`/`SDA/SCL LOW` |
| Instalação do ZIP via Magisk | **PASS** | `magisk --install-module build/camera_ultrawide_fix-v1.0.0.zip` -> `Done`, `modules_update/camera_ultrawide_fix` com `u:object_r:system_file:s0` e SHA-256 `46c0ae64...` |
| Observação pós-reboot | **NOTA** | `CAMIR_ID` e `CAMIR3_ID` mudaram de `"MIR_ERR"` para `"MVNIUXX090101"` (sensores `0`/`52` não foram reabertos após o reboot). |

## 6. Correção e Validação de Vídeo — Módulo `v1.1.0` (2026-12-27)

### 6.1 Causa raiz do travamento ao gravar vídeo (`tombstone_03..07`)
- O app estava salvo em `back_camcorder_resolution=83` (`3840x2160 @ 60fps`).
- Ao entrar em `VÍDEO` na `ID 50` (`S5K3P9`):
  - `VicomVendorConfig: Can not support format(w(3840), h(2160), fps(60))`
  - `ExynosCameraMCPipe: [CAM(4)][PIPE_3AA]-(m_setPipeInfo[3053]): m_setNodeInfo(W:32, H:64, buffer count:8) fail(Node:FLITE), ret(-38)`
  - `libexynosv4l2: failed to ioctl: VIDIOC_S_FMT (22 - Invalid argument)`
  - Timeout no `FrameProcessorBase` → `WatchDog` → `SIGABRT` (`ASSERT(m_transitState):Failed to wait Other state. curState 3 newState 5`).
- O mesmo erro `VIDIOC_S_FMT EINVAL` (`ret -38`) ocorreu em `1920x1080 @ 60fps` (`42`).

### 6.2 Matriz real de gravação na `ID 50` e frontal `ID 1`

| Resolução / FPS | Resultado | Evidência |
|---|---|---|
| Traseira `3840x2160 @ 60fps` (`83`) | **FAIL (crash)** | `W:32, H:64`, `VIDIOC_S_FMT EINVAL`, `SIGABRT` (`tombstone_03..07`) |
| Traseira `1920x1080 @ 60fps` (`42`) | **FAIL (crash)** | `VIDIOC_S_FMT EINVAL`, `Failed to initPipes. ret -38` |
| Traseira `3840x2160 @ 30fps` (`40`) | **PASS** | `20261227_153022.mp4` (`14 MB`), `provider` estável |
| Traseira `2288x1080 @ 30fps` (`92`) | **PASS** | `20261227_153128.mp4` (`4.7 MB`), `provider` estável |
| Traseira `1920x1080 @ 30fps` (`13`) | **PASS** | `20261227_153141.mp4` (`4.1 MB`) + pós-troca `20261227_153418.mp4` (`4.8 MB`) |
| Traseira `1440x1440 @ 30fps` (`52`) | **PASS** | `20261227_153053.mp4` (`4.1 MB`), `provider` estável |
| Traseira `1280x720 @ 30fps` (`14`) | **PASS** | `20261227_153105.mp4` (`2.7 MB`), `provider` estável |
| Frontal `1920x1080 @ 30fps` (`ID 1`) | **PASS** | `901(0 → 2005 ms)`, `provider` estável |

*(Todos os `.mp4` temporários de teste foram apagados ao final para preservar `/data`.)*

### 6.3 Validação da correção `v1.1.0` (`875b68d3...`)
- **Menu "Tamanho do vídeo" traseiro (`ID 50`):** apenas `BACK_CAMCORDER_RESOLUTION_UHD_30`, `FHD_30` e `HD_30` (nenhuma opção `60fps`).
- **Fallback com `shared_prefs=83` (`4K60`):** iniciou e gravou em `1920x1080 @ 30fps` (`20261227_153226.mp4`, `5.7 MB`, `provider` PID `27407` estável).
- **Descoberta na troca frontal → traseira:** `DimController.restoreDim` restaura `42`/`83` direto do `shared_prefs`; por isso o `customize.sh` da `v1.1.0` sanitiza `83`/`42`/`122`/`125` → `13` mantendo dono `u0_a103` e contexto `u:object_r:app_data_file:s0`.
- **Instalação real via `magisk --install-module`:** `83` → `13` sanitizado automaticamente, `modules_update/camera_ultrawide_fix` com SHA-256 `875b68d3...` e `u:object_r:system_file:s0`, gravação final `1080p30` (`0 → 1514 ms`) sem erros.
- **Testes unitários offline:** `8/8 OK (0.007s)`.
