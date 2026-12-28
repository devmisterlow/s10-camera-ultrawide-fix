# Relatório de Investigação Forense

## 1. Descoberta e Escopo

O aplicativo nativo de câmera (`com.sec.android.app.camera`) no Samsung Galaxy S10 apresentava encerramento com o diálogo `"Aviso" / "Erro na câmera."` imediatamente após abertura no modo traseiro padrão, acompanhado de quedas do serviço `vendor.samsung.hardware.camera.provider@4.0-service` (`SIGSEGV`).

O escopo acordado com o usuário foi: **concluir a investigação forense completa e preparar um patch Smali mínimo de fallback em `build/`, sem modificar `/system`, `/vendor`, partições, permissões, SELinux ou dados do dispositivo**.

## 2. Identificação Real do Ambiente (Verificada Empiricamente)

A hipótese inicial do enunciado sugeria LineageOS 23 / Android 16. A verificação real via SSH e ADB em `<SERVIDOR_LOCAL>` (`<HOST_LOCAL>`) **refutou** essa hipótese:

| Item | Hipótese inicial | Valor real confirmado |
|---|---|---|
| Modelo / variante | Samsung Galaxy S10 | `SM-G973F` (`beyond1` / `beyond1ltexx`), serial `<DEVICE_SERIAL>` |
| SoC / ABI | Qualcomm ou Exynos | **Exynos 9820** (`universal9820`, `arm64-v8a`) |
| Sistema operacional | LineageOS 23 / Android 16 | **Android 12 (SDK 31), One UI 4.1 (`40100`)** — nenhuma propriedade `ro.lineage.*` |
| Firmware / patch | Não informado | `samsung/beyond1ltexx/beyond1:12/SP1A.210812.016/G973FXXUGHVJ5:user/release-keys` (`2022-10-01`) |
| Kernel | Não informado | `4.14.113-Cruel Kernel M SebastianSNRL v1.0 N + #1 SMP PREEMPT Fri Sep 15 21:43:26 UTC 2023 aarch64` |
| SELinux | Não informado | `Enforcing` (`SEPF_SM-G973F_12_0001`) |
| Root | Disponível | `Magisk 26.3:MAGISK:R` (`26300`), `uid=0(root)`, `u:r:magisk:s0` |
| Bootloader / Knox | Não informado | `verifiedbootstate=orange`, `flash.locked=0`, `warranty_bit=1` |
| Armazenamento `/data` | Não informado | `109G` total, `108G` usado, **`0.9G–1.1G` livres (`99%–100%`)** |
| Armazenamento `/system` | Não informado | `5.3G` total, `5.2G` usado, **`163M` livres (`98%`)** |
| Armazenamento `/vendor` | Não informado | `1.0G` total, `962M` usado, **`104M` livres (`91%`)** |
| Servidor de trabalho | `<SERVIDOR_LOCAL>` | Debian 13 (`<HOST_LOCAL>`, `Linux 6.12.121+deb13-amd64`), diretório `<REPO_ROOT>/` |

> **Alerta de armazenamento:** `/data` está em `99%–100%` de ocupação. Embora não seja a causa dos timeouts I2C (`-121`), esse nível crítico pode provocar falhas de gravação de fotos, cache ou instabilidade geral do sistema.

> **Histórico de boot (`persist.sys.boot.reason.history`):**
> - `reboot,userrequested,1798018807` → `2026-12-23 06:40:07 -0300` (menos de 2 minutos após `tombstone_22` às `06:38:41`).
> - `shutdown,no_power,1797875663` → `2026-12-21 14:54:23 -0300`.
> A falha persistiu após o reboot, incluindo os crashes `tombstone_24..27`, `06`, `07` e `08`.

## 3. Preservação do Aplicativo Original

- **Caminho no dispositivo:** `/system/priv-app/SamsungCamera/SamsungCamera.apk` (`644 root:root`, `u:object_r:system_file:s0`, `41.285.017` bytes, `mtime 2008-12-31 12:00:00`).
- **Perfil ART:** `/system/priv-app/SamsungCamera/SamsungCamera.apk.prof` (`20.915` bytes).
- **Package / versão:** `com.sec.android.app.camera`, `versionCode=1200185000`, `versionName=12.0.01.85`, `minSdkVersion=31`, `targetSdkVersion=31`, `primaryCpuAbi=arm64-v8a`, `userId=10103`, `SYSTEM|PRIVILEGED`.
- **SHA-256 (`original/hashes/device-sha256.txt` e `pulled-sha256.txt`):**
  - `SamsungCamera.apk`: `3a9578167e0f4a2b47301ea6171a57a166246f48f3839c46eecb732d011b937d` (idêntico entre dispositivo e cópia `chmod 444` em `original/apk/SamsungCamera.apk`).
  - `SamsungCamera.apk.prof`: `45a75f125e5d947338658550273b5f4557c98ba92f67ee9a38adfe3ca8134859`.
- **Assinatura original (`tests/static/sig-original.txt` e `original/signatures/cert-info.txt`):**
  - APK Signature Scheme `v2=true` (`v1/v3/v3.1/v4=false`), 1 assinante.
  - DN: `EMAILADDRESS=android.os@samsung.com, CN=Samsung Cert, OU=DMC, O=Samsung Corporation, L=Suwon City, ST=South Korea, C=KR`.
  - SHA-256 do certificado: `34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42` (`notBefore=Jun 22 12:25:12 2011 GMT`, `notAfter=Nov 7 12:25:12 2038 GMT`).
- **Biblioteca nativa do HAL analisada (somente leitura):** `/vendor/lib/libexynoscamera3.so` (`1.870.260` bytes, `BuildId: 9cec088e352b40a6829f11ed2d402d89`, SHA-256: `d909892099933de66707ea1ef1e273fcf9877da24a39094518088376680eb47a`).

## 4. Ferramentas Utilizadas

- **No servidor `<HOST_LOCAL>`:** `adb` (`1.0.41 / 34.0.5-debian`), `git` (`2.47.3`), `readelf`, `objdump`, `strings`, `sha256sum`, `python3` (`3.13.5`), JDK 25 + `apktool.jar` (`3.0.3`), `rizin`, `plantuml.jar` (`1.2026.10`).
- **Na estação local:** JDK 21, Android SDK `build-tools/34.0.0` (`aapt2`, `zipalign`, `apksigner`, `d8`, `dexdump`), `platforms/android-34/android.jar`, `openssl`.
- **Sonda transitória de diagnóstico:** `CamDiag.java` compilado em `tests/camera/camdiag.dex` (não é APK nem substituição do app), executado via `app_process` apenas para isolar cada `cameraId` via Camera2 API e **removido** de `/data/local/tmp/camdiag.dex` ao término dos testes.

## 5. Logs e Evidências Coletados

- Diagnóstico de sistema: `logs/device-getprop.txt`, `logs/dumpsys-package-camera.txt`, `logs/dumpsys-media-camera.txt`, `logs/dumpsys-media-camera-proxy.txt`, `logs/appops-camera.txt`, `logs/activity-camera-pre.txt`, `logs/meminfo-pre.txt`, `logs/selinux-mode.txt`, `logs/root-id.txt`, `logs/pm-list-packages.txt`, `logs/samsung-camera-hwparam.txt`. *(Os logs brutos verbosos ficam em `.gitignore` para evitar vazar identificadores de outros apps/dispositivo.)*
- Reproduções e testes: `logs/camera-crash-repro-1.log`, `tests/camera/rear-i2c-20261224/` (`dmesg.log`, `logcat.log`, `during.png`), `tests/camera/test4-alternation.txt`, `tests/runtime/test5-test7-results.txt`, `tests/runtime/test9-log-audit.txt`, `tests/permissions/test6-permissions-audit.txt`, `tests/runtime/front-lifecycle-stability.log`.
- Tombstones nativos retidos: `logs/tombstone_03.txt` (`2026-12-18`), `logs/tombstone_22.txt` (`2026-12-23 06:38:41`), `logs/tombstone_24.txt` (`2026-12-23 22:15:13`), além de `tombstone_05`, `06`, `07`, `08` confirmados no dispositivo (total retido: `64`).
- Engenharia reversa: `analysis/manifest/AndroidManifest.xml`, `analysis/findings/camera-feature.xml`, `analysis/findings/floating_feature_camera.xml`, `analysis/native-libraries/elf-audit.txt`, `source/original-project/ShootingModeMap.smali.orig`, `patches/smali/0001-fallback-rear-seamless-zoom-to-ultrawide.patch`.
- Auditoria independente: `tests/reports/camera-qa-forensics-report.md`.

## 6. Hipóteses Levantadas e Matriz de Sensores

Foram testadas as hipóteses de permissão/AppOps, incompatibilidade de API Android 16, falha exclusiva do APK, interferência de módulos Magisk, corrupção de bibliotecas nativas (`ELF`), falha de kernel/HAL e falha elétrica I2C.

A matriz de isolamento por sensor confirmou que **somente** o subconjunto traseiro dependente de `10860000.hsi2c` e `10890000.hsi2c` falha:

| `cameraId` | Sensor / Papel | Barramento I2C | Resultado empírico |
|---|---|---|---|
| `0` | Traseira principal wide (`SAK2L4`, `4.32 mm`) | `10860000.hsi2c` + `10890000.hsi2c` | **FALHA** (`-121` / `-11`, `CAMERA_ERROR (3)`, derruba `provider@4.0-service`) |
| `52` | Traseira teleobjetiva (`S5K3M3`, `6.00 mm`) | `108D0000.hsi2c` + `10890000.hsi2c` | **FALHA** (CIS responde `0xA301`, atuador `AK737x` falha `-121`; oculto para `CamDiag`) |
| `20` | Câmera lógica traseira (`0`, `52`, `50`) | Combina `0`, `52`, `50` | **FALHA** (`"Erro na câmera."`, `am_crash (-5)`, `SIGSEGV` ao fechar) |
| `21`, `23`, `50` | Aliases/lógicos ocultos (`50` = UW `S5K3P9`) | — | `IllegalArgumentException: Unknown camera ID` em `CamDiag` (`isHiddenCameraAvailable: false`) |
| `2` | Traseira ultra-wide pública (`S5K3P9`, `1.80 mm`, foco fixo) | `10870000.hsi2c` | **PASS** (`FRAME OK 640x480`, `error=0`, sem crash do provider) |
| `1` | Frontal (`S5K3J1`, `3.30 mm`) | `10880000` + `108F0000.hsi2c` | **PASS** (`FRAME OK 640x480`, preview `279 ms` e foto `20261224_041920.jpg` no app original) |
| `3` | Frontal dynamic FOV crop (`S5K3J1`, `3.30 mm`) | `10880000` + `108F0000.hsi2c` | **PASS** (`FRAME OK 640x480`, `error=0`, fechamento limpo) |

A análise detalhada das hipóteses descartadas e da causa raiz em 3 camadas está em [`root-cause-analysis.md`](root-cause-analysis.md).
