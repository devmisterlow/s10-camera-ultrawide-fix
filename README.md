<div align="center">

<img src="docs/images/banner.jpg" alt="S10 Camera Ultrawide Fallback — Magisk Module" width="100%" />

# S10 Camera Ultrawide Fallback (`camera_ultrawide_fix`)

**Módulo Magisk + Investigação Forense Completa para o Samsung Galaxy S10 (`SM-G973F` / `beyond1`)**

[![Release](https://img.shields.io/badge/release-v1.1.0-238636?style=for-the-badge)](https://github.com/devmisterlow/s10-camera-ultrawide-fix/releases/tag/v1.1.0)
[![Device](https://img.shields.io/badge/device-SM--G973F%20(beyond1)-1f6feb?style=for-the-badge)](#-dispositivo-e-ambiente-validado)
[![Android](https://img.shields.io/badge/Android-12%20%7C%20One%20UI%204.1-3ddc84?style=for-the-badge&logo=android&logoColor=white)](#-dispositivo-e-ambiente-validado)
[![Magisk](https://img.shields.io/badge/Magisk-v20.4%2B%20(Magic%20Mount)-00af9c?style=for-the-badge)](#-tutorial-de-instala%C3%A7%C3%A3o-e-uso)
[![Tests](https://img.shields.io/badge/unit%20tests-8%2F8%20passing-2ea043?style=for-the-badge)](#-testes-e-valida%C3%A7%C3%A3o)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow?style=for-the-badge)](LICENSE)

> **Resumo:** Quando os barramentos I2C das câmeras traseiras principal (`ID 0` / `SAK2L4`) e teleobjetiva (`ID 52` / `AK737x`) entram em falha elétrica (`SDA LOW, SCL LOW`), o aplicativo original **Samsung Câmera** exibe `"Erro na câmera."` e fecha — bloqueando até as câmeras saudáveis. Este módulo Magisk **restaura o uso normal do app original** redirecionando os modos traseiros para a lente **ultra-wide saudável (`ID 50`, `S5K3P9`)**, desativando modos de vídeo incompatíveis (`60fps`, `super-vdis`, `hdr10`) e preservando `/system`, `/vendor` e a assinatura Samsung.

[Objetivo](#-objetivo-do-projeto) •
[Antes vs. Depois](#-antes-vs-depois) •
[Causa Raiz](#-causa-raiz-confirmada-em-3-camadas) •
[Tutorial de Uso](#-tutorial-de-instala%C3%A7%C3%A3o-e-uso) •
[Testes e Validação](#-testes-e-valida%C3%A7%C3%A3o) •
[Compilar do Zero](#-compilar-do-zero-xp--trunk-based-development) •
[Artigo Forense Completo](docs/artigo-analise-forense-camera-s10.md) •
[Documentação](#-documenta%C3%A7%C3%A3o-completa)

</div>

---

## 🎯 Objetivo do Projeto

Este repositório tem **dois objetivos complementares**:

1. **Entrega prática (pronta para uso):** fornecer o módulo Magisk flashável **`camera_ultrawide_fix` (`v1.1.0`)**, 100% reversível e sem alterar `/system`, `/vendor` ou o APK oficial `SamsungCamera.apk`, permitindo:
   - Abrir o aplicativo original **Samsung Câmera** sem `"Erro na câmera."`;
   - Fotografar com a lente traseira ultra-wide (`ID 50`, `S5K3P9`) e com a câmera frontal (`ID 1`/`3`, `S5K3J1`);
   - Alternar livremente entre câmera traseira e frontal sem crash;
   - Gravar vídeos em **4K30 (`3840x2160`), Full (`2288x1080`), FHD30 (`1920x1080`), 1:1 (`1440x1440`) e HD30 (`1280x720`)** na traseira e **FHD30** na frontal sem travar o `camera.provider`.
2. **Documentação forense reproduzível:** registrar com rigor de engenharia (evidências de kernel `dmesg`, `hwparam`, tombstones, análise ELF/Smali, diagramas PlantUML, auditoria independente `CAMERA-QA-FORENSICS` e testes unitários/runtime) exatamente *por que* o erro acontece e *por que* o redirecionamento lógico via Magic Mount supera patch de APK ou *return 0* falso no kernel/HAL.

> **Importante:** este módulo **não repara hardware defeituoso** e **não cria nenhum aplicativo de câmera alternativo**. Se os sensores `0` e `52` estiverem fisicamente danificados ou com mal contato, apenas inspeção/reparo físico (ou descarte de kernel customizado) poderá recuperá-los.

---

## 🔀 Antes vs. Depois

<p align="center">
  <img src="docs/images/before-after-flow.svg" alt="Fluxo comparativo antes e depois do módulo Magisk" width="100%" />
</p>

| Aspecto | Sem o módulo | Com `camera_ultrawide_fix` `v1.1.0` |
|---|---|---|
| Abertura normal (`FOTO`) | ❌ `"Erro na câmera." (-5)` + `SIGSEGV` no HAL | ✅ Abre `Camera ID: 50` (ultra-wide `S5K3P9`) |
| Captura de foto traseira | ❌ Falha (I2C `-121` / `ret -38`) | ✅ `4032x3024`, `1.80 mm` (`f/2.2`) |
| Alternância traseira ↔ frontal | ❌ App fecha / `provider` trava em D-state | ✅ Alternância instantânea `ID 50 ↔ ID 1` |
| Gravação de vídeo traseiro | ❌ Crash em `4K60`/`1080p60` (`SIGABRT`) | ✅ `4K30`, `2288x1080@30`, `1080p30`, `1440x1440@30`, `720p30` |
| Gravação de vídeo frontal | ⚠️ Bloqueada quando o app abria na traseira | ✅ `1080p30` (`ID 1`) estável |
| `/system`, `/vendor` e APK | Intactos | **Intactos** (apenas Magic Mount + sanitização de prefs 60fps) |
| Reversão | — | Desativar/remover no app Magisk e reiniciar |

---

## 📱 Dispositivo e Ambiente Validado

| Item | Valor Real Verificado |
|---|---|
| Modelo / Codinome | Samsung Galaxy S10 — `SM-G973F` (`beyond1` / `beyond1ltexx`, Exynos 9820) |
| Sistema / Firmware | Android 12 (SDK 31), One UI 4.1 (`SP1A.210812.016.G973FXXUGHVJ5`) |
| Kernel observado | `4.14.113-Cruel Kernel M SebastianSNRL v1.0 N +` |
| Root | Magisk `26.3` (`util_functions.sh` `30700`), SELinux `Enforcing` |
| App de câmera | `com.sec.android.app.camera` `12.0.01.85` (original, SHA-256 `3a957816...`) |
| `camera-feature.xml` original | `cf2083361c79853c33b195a7bf5381b8702b14330c43add8c89fb2f8e0f98129` |
| `camera-feature.xml` do módulo | `875b68d35751ba038fab6aa8d3e2cb2aecd7a9490b1b1c6480d1f0452943d25b` |

### Matriz de sensores do aparelho

| Sensor / Posição | ID lógico/físico | Barramento I2C | Estado |
|---|---|---|---|
| Principal traseira (`SAK2L4`) | `0` (via `20`) | `10860000.hsi2c` (`0-0010`) | ❌ `SDA/SCL LOW`, `tx timeout`, `ret -121` |
| Teleobjetiva traseira (`S5K3M3` + `AK737x`) | `52` (via `20`) | CIS `108D0000.hsi2c` / AF `10890000.hsi2c` | ❌ CIS respondeu `0xA301`; AF falha em `-121` (`SDA/SCL LOW`) |
| Ultra-wide traseira (`S5K3P9`, foco fixo) | `50` (oculto) / `2` (público) | Saudável (`rear2_hwparam=0`) | ✅ **Usada pelo módulo** (até 30fps) |
| Frontal (`S5K3J1`) | `1` / `3` (crop) | Saudável (`front_hwparam=0`) | ✅ Funcionando normalmente |

---

## 🔍 Causa Raiz Confirmada (em 3 Camadas)

1. **Camada 1 — Kernel / Barramento I2C (causa primária):**
   - `10860000.hsi2c` (`SAK2L4`, posição `0`) e `10890000.hsi2c` (atuador `AK737x` / EEPROM) falham com `SDA line : LOW, SCL line : LOW`, `SCL line is still LOW!!!`, `tx timeout` e `-121` (`EREMOTEIO`), fazendo `fimc_is_sensor_s_input` retornar `-11`/`-121` e `exynos_v4l2_s_input` falhar com `-38`.
   - *Observação de 2026-12-27:* após um reboot, `CAMIR_ID`/`CAMIR3_ID` mudaram de `"MIR_ERR"` para `"MVNIUXX090101"` (EEPROM intermitente), porém o reteste direto `CamDiag 0` confirmou que `10860000.hsi2c` permaneceu travado em `LOW`.
2. **Camada 2 — Vendor HAL (`libexynoscamera3.so`, bug secundário):**
   - No teardown após erro de abertura, `ExynosCameraMCPipe::isThreadRunning()+10` (`0xd4b3f`, `file off 0xd3b34`) desreferencia `*(this + 0x25a0)` sem *null-check* → `pthread_mutex_lock(0xc)` → `SIGSEGV (SEGV_MAPERR)`.
3. **Camada 3 — APK + Configuração de Vídeo:**
   - Com `SUPPORT_SEAMLESS_ZOOM=true`, `ShootingModeMap` abre o ID lógico `20` (que inclui `0` e `52`), encerrando o app em `"Erro na câmera." (-5)`.
   - Redirecionar para `ID 50` com `BACK_WIDE_CAMERA_ID=50` duplicado dispara `IllegalArgumentException: lower must be less than or equal to upper` em `ZoomLensListAdapter.isSelectedChild`.
   - Manter `60fps` (`4K60`/`1080p60`) na `ID 50` causa `m_setPipeInfo(W:32, H:64)` → `VIDIOC_S_FMT EINVAL (-38)` → `WatchDog` → `SIGABRT` (`ASSERT(m_transitState)`), agravado por `DimController.restoreDim` restaurar códigos `83`/`42` direto de `shared_prefs`.

<details>
<summary><b>Ver diagramas técnicos completos (Arquitetura, Crash e Fallback)</b></summary>

### Arquitetura de Componentes
<p align="center">
  <img src="docs/diagrams/component-architecture.svg" alt="Arquitetura de componentes da câmera" width="100%" />
</p>

### Sequência do Crash
<p align="center">
  <img src="docs/diagrams/camera-crash-sequence.svg" alt="Sequência de crash no HAL Exynos" width="100%" />
</p>

### Sequência de Fallback
<p align="center">
  <img src="docs/diagrams/camera-fallback-sequence.svg" alt="Sequência de fallback para ultra-wide" width="100%" />
</p>

</details>

---

## ⚙️ O Que o Módulo Altera Exatamente

O módulo **substitui apenas `/system/cameradata/camera-feature.xml`** via **Magic Mount** (sem tocar em `/system` nem re-assinar `SamsungCamera.apk`) — veja o diff exato em [`patches/resources/camera-feature.ultrawide.patch`](patches/resources/camera-feature.ultrawide.patch):

| Chave em `camera-feature.xml` | Original | Módulo `v1.1.0` | Por quê |
|---|---|---|---|
| `SUPPORT_SEAMLESS_ZOOM` | `true` | `false` | Impede abertura do ID lógico `20` (`0` + `52` + `50`). |
| `BACK_NORMAL_CAMERA_ID` | *(ausente → `0`)* | `50` | `CameraId.getDeviceId(0)` passa a abrir a ultra-wide `S5K3P9`. |
| `BACK_WIDE_CAMERA_ID` | `50` | `-1` | Evita ID duplicado `normal == wide` (crash `ZoomLensListAdapter`). |
| `BACK_TELE_CAMERA_ID` | `52` | `-1` | Desativa a teleobjetiva com falha de AF em `10890000.hsi2c`. |
| `SUPPORT_BACK_DUAL_PORTRAIT` | `true` | `false` | Evita modos dual-câmera envolvendo `ID 0`. |
| `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT` | `true` | `false` | Evita modos dual-câmera envolvendo `ID 0`. |
| `SUPPORT_BACK_WIDE_PRO` | `true` | `false` | Remove seletor de lente duplicada no modo Pro. |
| `BACK_CAMCORDER_RESOLUTION_FEATURE_MAP_*_60FPS` (4 tags) | `true` | `false` | `S5K3P9` não suporta 60fps no `fimc-is` (`VIDIOC_S_FMT EINVAL`). |
| `super-vdis`, `seamless-zoom-support`, `hdr10` (vídeo traseiro) | `true` | `false` | Desativa recursos incompatíveis com a lente `ID 50`. |
| `SUPPORT_HYPER_LAPSE_SUPER_STEADY` | `true` | `false` | Evita Super Steady dependente de câmera principal/OIS. |

Além disso, o `customize.sh` executa **sanitização segura** em `/data/data/com.sec.android.app.camera/shared_prefs/com.sec.android.app.camera_preferences.xml`: se encontrar preferências traseiras de 60fps (`83`, `42`, `122`, `125`), converte automaticamente para `13` (`1080p30`) preservando dono (`u0_a103`) e contexto SELinux (`u:object_r:app_data_file:s0`).

---

## 📖 Tutorial de Instalação e Uso

### Pré-requisitos
- Samsung Galaxy S10 **`SM-G973F` (`beyond1`)** com **Android 12 / One UI 4.1 (`G973FXXUGHVJ5`)** *(se o firmware for diferente, o instalador exibe aviso de SHA-256 para validação cautelosa)*.
- **Magisk `v20.4+`** instalado e funcional.
- **Espaço livre em `/data`** (recomendado liberar espaço caso esteja perto de 100%).

### Método 1 — Instalar pelo App Magisk (Recomendado)

1. Baixe o pacote pronto para uso na aba **[Releases → `v1.1.0`](https://github.com/devmisterlow/s10-camera-ultrawide-fix/releases/tag/v1.1.0)**:
   - Arquivo: `camera_ultrawide_fix-v1.1.0.zip` (`5321 bytes`)
   - SHA-256: `2d2928d72c285dec115ccd759b2ac3380b54e1054500aa6cf8df8f1cf92c26e2`
2. Transfira o `.zip` para a pasta `Download` do celular.
3. Abra o aplicativo **Magisk**.
4. Toque em **Módulos** → **Instalar do armazenamento**.
5. Selecione `camera_ultrawide_fix-v1.1.0.zip`.
6. Aguarde a saída confirmar:
   - `Dispositivo detectado: SM-G973F (beyond1)`
   - `Configuracao aplicada (Magic Mount, sem alterar /system)`
   - `Done`
7. Toque em **Reiniciar**.

### Método 2 — Instalar via ADB (PC / Servidor com USB)

```bash
# 1. Envie o ZIP para o aparelho
adb push build/camera_ultrawide_fix-v1.1.0.zip /data/local/tmp/

# 2. Instale usando o instalador oficial do Magisk
adb shell "su -c 'magisk --install-module /data/local/tmp/camera_ultrawide_fix-v1.1.0.zip'"

# 3. Limpe o arquivo temporário e reinicie
adb shell rm -f /data/local/tmp/camera_ultrawide_fix-v1.1.0.zip
adb reboot
```

### Como conferir se está ativo

```bash
# Confirmar hash do camera-feature.xml montado pelo Magisk
adb shell "su -mm -c 'sha256sum /system/cameradata/camera-feature.xml'"
# Saída esperada:
# 875b68d35751ba038fab6aa8d3e2cb2aecd7a9490b1b1c6480d1f0452943d25b

# Abrir o app original e checar o ID de câmera ativo
adb shell am start -n com.sec.android.app.camera/.Camera
adb shell "dumpsys media.camera | grep -A 4 'Active Camera Clients:'"
# Saída esperada: Camera ID: 50 (ou Camera ID: 1 se estiver na câmera frontal)
```

### Como desativar ou desinstalar (Reversão 100%)

- **Pelo app Magisk:** acesse **Módulos → S10 Camera Ultrawide Fallback**, desative (ou toque em **Remover**) e reinicie.
- **Via ADB + root:**
  ```bash
  # Desativar temporariamente
  adb shell "su -c 'touch /data/adb/modules/camera_ultrawide_fix/disable'" && adb reboot

  # Remover permanentemente
  adb shell "su -c 'rm -rf /data/adb/modules/camera_ultrawide_fix'" && adb reboot
  ```

### Workaround sem root / sem módulo (somente câmera frontal)

Caso não queira instalar o módulo, o próprio `SamsungCamera.apk` original permite abrir diretamente a câmera frontal saudável (`ID 1`):

```bash
adb shell am start -a android.media.action.STILL_IMAGE_CAMERA \
  -n com.sec.android.app.camera/.executor.AssistantActionActivity \
  --ez com.google.assistant.extra.USE_FRONT_CAMERA true
```

### Solução de Problemas (Troubleshooting)

| Sintoma | Causa provável | Como resolver |
|---|---|---|
| App ainda mostra `"Erro na câmera."` após instalar | Aparelho não foi reiniciado ou módulo está desativado no Magisk | Verifique em **Magisk → Módulos** se está ativo e reinicie o aparelho. |
| `provider@4.0-service` ficou travado após testar `ID 0` | Thread presa em D-state no `exynos5-hsi2c` | Reinicie o aparelho (`adb reboot`). |
| Vídeo fecha ao alternar da frontal para traseira | App estava em `60fps` (`83`/`42`) antes de atualizar | Reinstale a **`v1.1.0`** (o `customize.sh` sanitiza `shared_prefs` para `13` / `1080p30`). |
| Aviso `SHA-256 diferente do esperado` na instalação | Firmware diferente de `G973FXXUGHVJ5` | Teste com cautela; se houver problema, remova o módulo pelo Magisk ou modo de segurança. |
| Falha ao salvar fotos/vídeos | Partição `/data` cheia (observado `~100%` em testes) | Libere espaço em `/data` antes de gravar vídeos longos. |

---

## ✅ Testes e Validação

### 1. Testes unitários automatizados (offline)

```bash
python3 -m unittest discover -s tests/unit -v
# Ran 8 tests in 0.007s — OK
```

Cobertura em [`tests/unit/test_magisk_module.py`](tests/unit/test_magisk_module.py):
- Hashes SHA-256 do XML original e do XML corrigido;
- Diff mínimo exato (apenas as tags e atributos esperados alterados);
- Guarda de regressão garantindo `BACK_NORMAL_CAMERA_ID != BACK_WIDE_CAMERA_ID` (`ZoomLensListAdapter`);
- Guarda de regressão garantindo todos os `*_60FPS`, `super-vdis`, `seamless-zoom-support`, `hdr10` e `SUPPORT_HYPER_LAPSE_SUPER_STEADY` desativados;
- Campos obrigatórios de `module.prop` (`v1.1.0` / `versionCode=110`), hashes e sanitização em `customize.sh`;
- Validação sintática `sh -n` / `bash -n` de todos os scripts shell;
- Build ZIP byte-a-byte determinístico, integridade CRC (`testzip() == None`), entradas obrigatórias e permissões `0755`/`0644`.

### 2. Resultados reais no `SM-G973F`

| Caso de Teste | Resultado | Evidência |
|---|---|---|
| Abertura normal (`FOTO`) | ✅ **PASS** | `Camera ID: 50`, `ZoomLensListAdapter: getItemCount()=1, isSelected=true` |
| Captura foto traseira (`ID 50`) | ✅ **PASS** | EXIF `4032x3024`, `1.80 mm` (`13 mm` eq), `f/2.2` (`3.317.944 B`) |
| Troca e captura frontal (`ID 1`) | ✅ **PASS** | EXIF `2944x2208`, `3.30 mm` (`32 mm` eq), `f/1.9` (`1.455.529 B`) |
| Vídeo traseiro `3840x2160 @ 30fps` (`4K30`) | ✅ **PASS** | Gravado (`14 MB`), `provider` estável |
| Vídeo traseiro `2288x1080 @ 30fps` (`Full`) | ✅ **PASS** | Gravado (`4.7 MB`), `provider` estável |
| Vídeo traseiro `1920x1080 @ 30fps` (`FHD30`) | ✅ **PASS** | Gravado (`4.1 MB` + `4.8 MB` pós-troca), `provider` estável |
| Vídeo traseiro `1440x1440 @ 30fps` (`1:1`) | ✅ **PASS** | Gravado (`4.1 MB`), `provider` estável |
| Vídeo traseiro `1280x720 @ 30fps` (`HD30`) | ✅ **PASS** | Gravado (`2.7 MB`), `provider` estável |
| Vídeo frontal `1920x1080 @ 30fps` (`ID 1`) | ✅ **PASS** | `onInfo 901(0 → 2005 ms)`, `provider` estável |
| Vídeo traseiro `4K60` / `FHD60` | 🛡️ **Bloqueados** | Desativados no XML (antes: `VIDIOC_S_FMT EINVAL`, `SIGABRT`) |
| Menu "Tamanho do vídeo" traseiro | ✅ **PASS** | Apenas `UHD_30`, `FHD_30`, `HD_30` (zero opções 60fps) |
| Sanitização `83` (`4K60`) → `13` (`1080p30`) | ✅ **PASS** | `customize.sh` manteve `u0_a103` e `u:object_r:app_data_file:s0` |
| Instalação via `magisk --install-module` | ✅ **PASS** | Staged em `modules_update/camera_ultrawide_fix` (`u:object_r:system_file:s0`) |
| Reteste direto `CamDiag 0` (`SAK2L4`) | ❌ **I2C LOW** | `10860000.hsi2c`: `SDA/SCL LOW`, `ret -121` / `-38` |

---

## 🛠️ Compilar do Zero (XP + Trunk-Based Development)

Requisitos: apenas **Python 3.10+** (zero dependências externas).

```bash
# 1. Clone o repositório
git clone https://github.com/devmisterlow/s10-camera-ultrawide-fix.git
cd s10-camera-ultrawide-fix

# 2. Rode os testes unitários
python3 -m unittest discover -s tests/unit -v

# 3. Gere o ZIP flashável determinístico + build/SHA256SUMS.txt
python3 scripts/build-magisk-module.py
# Saída: build/camera_ultrawide_fix-v1.1.0.zip
```

**Fluxo de engenharia adotado:**
- **Trunk-Based Development:** integração direta na branch `main` em commits pequenos, atômicos e testados (Conventional Commits). Branch curta `fix/rear-ultrawide-config` integrada em `12f2666`.
- **Práticas XP:** fonte única da verdade (`patches/resources/camera-feature.ultrawide.xml`), design simples e mínimo, testes automatizados de regressão a cada mudança, build determinístico e validação real no dispositivo.
- **Branch arquivada (`fix/camera-crash`, `b03dfc8`):** PoC estática Smali mantida isolada (não mergeada por bloqueio de assinatura `testkey` vs Samsung).

---

## 📚 Documentação Completa

- **[`docs/artigo-analise-forense-camera-s10.md`](docs/artigo-analise-forense-camera-s10.md)** — artigo técnico completo (passo a passo, logs, scripts, casos de uso e sequência PlantUML)
- [`docs/magisk-module.md`](docs/magisk-module.md) — guia operacional detalhado do módulo Magisk
- [`docs/release-v1.1.0.md`](docs/release-v1.1.0.md) — notas oficiais da release `v1.1.0`
- [`docs/rca-hardware-i2c-20261224.md`](docs/rca-hardware-i2c-20261224.md) — resumo executivo da falha física I2C
- [`docs/root-cause-analysis.md`](docs/root-cause-analysis.md) — cadeia causal completa em 3 camadas
- [`docs/investigation.md`](docs/investigation.md) — coleta, ambiente real e matriz de sensores
- [`docs/architecture.md`](docs/architecture.md) — arquitetura real verificada no DEX, HAL e kernel
- [`docs/solution.md`](docs/solution.md) — solução implantada, alternativas e PoC Smali
- [`docs/validation.md`](docs/validation.md) — evidências completas de testes 1–9 e vídeo `v1.1.0`
- [`docs/test-plan.md`](docs/test-plan.md) — plano de validação pós-reparo físico
- [`tests/reports/camera-qa-forensics-report.md`](tests/reports/camera-qa-forensics-report.md) — relatório independente de QA
- [`CHANGELOG.md`](CHANGELOG.md) — histórico de versões

---

## 📁 Estrutura do Repositório

```text
.
├── magisk-module/                         # Estrutura do módulo Magisk (v1.1.0)
│   ├── META-INF/com/google/android/       # update-binary + updater-script (#MAGISK)
│   ├── auto_mount                         # Marcador de compatibilidade
│   ├── customize.sh                       # Checagem de modelo/SHA-256 + sanitização 60fps
│   └── module.prop                        # Metadados do módulo
├── patches/resources/
│   ├── camera-feature.ultrawide.xml       # Fonte única da verdade (875b68d3...)
│   └── camera-feature.ultrawide.patch     # Diff unificado vs original (cf208336...)
├── scripts/
│   ├── build-magisk-module.py             # Builder ZIP determinístico + SHA256SUMS
│   └── ultrawide-workaround.sh            # Contorno temporário via bind-mount
├── tests/
│   ├── unit/test_magisk_module.py         # Suíte offline unittest (8/8 OK)
│   ├── camera/                            # Matriz de sensores 1→2→3
│   ├── permissions/, runtime/, static/    # Evidências e auditoria DEX/APK
│   └── reports/                           # Relatório independente CAMERA-QA-FORENSICS
├── analysis/                              # camera-feature.xml original, manifest, ELF audit
├── logs/                                  # Tombstones e logs higienizados
├── original/                              # Hashes e metadados da assinatura Samsung original
├── docs/
│   ├── images/                            # Banner e diagrama Antes vs. Depois
│   └── diagrams/                          # 9 diagramas PlantUML (.puml + .svg)
├── build/SHA256SUMS.txt                   # Hashes oficiais dos artefatos
├── CHANGELOG.md
└── LICENSE                                # MIT
```

---

## ⚠️ Limitações Conhecidas

- A lente ultra-wide (`ID 50`, `S5K3P9`) possui **foco fixo** (`1.80 mm`, `f/2.2`) e não oferece zoom óptico/tele (`52`) nem foco automático.
- Modos secundários que apontam para IDs fixos fora de `BACK_NORMAL_CAMERA_ID` (ex.: Retrato traseiro/`23`, Câmera lenta/`0`, Super Slow Motion) podem continuar falhando na traseira.
- Para descartar 100% qualquer influência do `Cruel Kernel 4.14.113`, recomenda-se testar uma vez em **kernel stock** antes de trocar módulos de câmera ou reparar a placa/flex.

## 🔐 Segurança, Privacidade e Integridade

- Nenhum APK proprietário, chave privada, log bruto de `logcat`/`dumpsys`, número de série ou endereço IP interno é versionado neste repositório (ver `.gitignore`).
- **SHA-256 principais:**
  - `analysis/findings/camera-feature.xml` (original): `cf2083361c79853c33b195a7bf5381b8702b14330c43add8c89fb2f8e0f98129`
  - `patches/resources/camera-feature.ultrawide.xml` (`v1.1.0`): `875b68d35751ba038fab6aa8d3e2cb2aecd7a9490b1b1c6480d1f0452943d25b`
  - `build/camera_ultrawide_fix-v1.1.0.zip` (Release): `2d2928d72c285dec115ccd759b2ac3380b54e1054500aa6cf8df8f1cf92c26e2`
  - `SamsungCamera.apk` original (não incluído): `3a9578167e0f4a2b47301ea6171a57a166246f48f3839c46eecb732d011b937d`

## 📄 Licença

Distribuído sob a licença **MIT** — consulte [`LICENSE`](LICENSE).

*Aviso: este projeto documenta uma solução técnica em um dispositivo próprio com root. Não redistribui binários proprietários da Samsung.*
