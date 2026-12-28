# Changelog

Todas as mudanças relevantes deste repositório de investigação forense seguem Conventional Commits e Trunk-Based Development.

## [1.2.0] - 2026-12-27

### Corrigido
- **Travamento ao gravar vídeo (`SIGABRT` em `ExynosCamera::m_transitState`):** o usuário relatou crash ao gravar vídeo; reproduzido em `tombstone_03..07` com `back_camcorder_resolution=83` (`3840x2160_60FPS`) e também em `42` (`1920x1080_60FPS`). O sensor `S5K3P9` (`ID 50`) não suporta 60fps no `fimc-is`, falhando em `m_setPipeInfo(W:32, H:64)` (`VIDIOC_S_FMT EINVAL`, `ret -38`).
- Desativadas em `patches/resources/camera-feature.ultrawide.xml` (`875b68d3...`) as 4 entradas traseiras `*_60FPS`, além de `super-vdis`, `seamless-zoom-support`, `hdr10` e `SUPPORT_HYPER_LAPSE_SUPER_STEADY`.
- Módulo Magisk atualizado para **`v1.1.0` (`versionCode=110`)** (`build/camera_ultrawide_fix-v1.1.0.zip`, SHA-256 `2d2928d7...`) com sanitização no `customize.sh` de preferências antigas `83`/`42`/`122`/`125` → `13` (`1080p30`), evitando restauração via `DimController.restoreDim` na troca frontal → traseira.
- Testes unitários ampliados (`tests/unit/test_magisk_module.py`: `8/8 OK`) e matriz real de gravação validada em `3840x2160@30`, `2288x1080@30`, `1920x1080@30`, `1440x1440@30`, `1280x720@30` e frontal `1920x1080@30`.

## [1.1.0] - 2026-12-27

### Adicionado
- Módulo Magisk flashável `camera_ultrawide_fix` (`v1.0.0`) em `magisk-module/`, builder determinístico `scripts/build-magisk-module.py` e `build/SHA256SUMS.txt` (`build/*.zip` ignorado no Git).
- Patch unificado `patches/resources/camera-feature.ultrawide.patch` com o diff mínimo de 7 chaves XML.
- Suíte de testes automatizados offline `tests/unit/test_magisk_module.py` (`7/7 OK`, incluindo guarda de regressão do `ZoomLensListAdapter`).
- Documentação operacional em `docs/magisk-module.md` e registros da validação real de 2026-12-27 em `docs/validation.md`, `docs/solution.md`, `docs/changelog.md` e `README.md`.

### Corrigido
- Crash `IllegalArgumentException: lower must be less than or equal to upper` em `ZoomLensListAdapter.isSelectedChild` ao definir `BACK_WIDE_CAMERA_ID=-1` (junto de `SUPPORT_BACK_DUAL_PORTRAIT=false`, `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT=false` e `SUPPORT_BACK_WIDE_PRO=false`).
- Branch curta `fix/rear-ultrawide-config` (`5f939d0`) integrada em `main` seguindo Trunk-Based Development.

## [1.0.0] - 2026-12-24

### Adicionado
- Preservação imutável e hashes SHA-256 do `SamsungCamera.apk` original (`3a957816...`) e `.prof` (`45a75f12...`) em `original/`.
- Backup do `ShootingModeMap.smali.orig` antes da PoC em `source/original-project/`.
- Evidências de testes (matriz `1→2→3`, 3 ciclos na frontal, permissões/AppOps, auditoria de logs, integridade estática e equivalência de `97.113` métodos DEX) em `tests/`.
- Relatório independente do subagente `CAMERA-QA-FORENSICS` em `tests/reports/camera-qa-forensics-report.md`.
- Evidências não sensíveis de análise (`AndroidManifest.xml`, `elf-audit.txt`, `camera-feature.xml`, `floating_feature_camera.xml`, `hwparam`, `tombstone_03/22/24`).
- Documentação completa (`docs/investigation.md`, `root-cause-analysis.md`, `solution.md`, `validation.md`, `architecture.md`, `test-plan.md`, `changelog.md`, `rca-hardware-i2c-20261224.md`) e 6 diagramas PlantUML em `docs/diagrams/`.

### Mantido em branch separada (não mergeado em `main`)
- `fix/camera-crash` (`b03dfc8`): patch Smali mínimo de PoC (`ShootingModeMap.smali`: `const/16 v2, 0x14 → 0x65`) e `build/SHA256SUMS.txt`. Não mergeado por ser não validado em runtime (assinatura `testkey`) e apresentar risco em `MULTI_RECORDING (33)` e dependência do ID oculto `50`.

### Corrigido na documentação (apontamentos `CAMERA-QA-FORENSICS`)
- Offset exato do `SIGSEGV` em `libexynoscamera3.so`: `isThreadRunning()+10` (`0xd4b3f`, `*(this + 0x25a0)`) e não `+28` (`*(this + 0x25a4)`).
- Detalhe da posição `2` (`S5K3M3`): CIS responde `Rev. 0xA301` em `108D0000.hsi2c`; a falha `-121` ocorre no atuador `AK737x` em `10890000.hsi2c`.
