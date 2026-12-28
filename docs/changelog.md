# Changelog Técnico da Investigação

O histórico consolidado também está disponível na raiz em [`../CHANGELOG.md`](../CHANGELOG.md).

## [2026-12-24] — Conclusão forense, auditoria QA e documentação

- **Confirmado:** causa raiz primária em hardware/I2C (`10860000.hsi2c` / `SAK2L4` e `10890000.hsi2c` / atuador `AK737x`, persistente após reboot de `2026-12-23 06:40:07`).
- **Confirmado (com correção QA):** bug secundário em `libexynoscamera3.so` `ExynosCameraMCPipe::isThreadRunning()` (`0xd4b34`, `file off 0xd3b34`) — crash real em `+10` (`0xd4b3f`) desreferenciando `*(this + 0x25a0)`, embora `*(this + 0x25a4)` também não possua *null-check*.
- **Confirmado (precisão QA):** na posição `2` (`S5K3M3`), o CIS em `108D0000.hsi2c` responde (`Rev. 0xA301`) e apenas o atuador em `10890000.hsi2c` falha (`-121`), explicando `I2CR3_AF: 4→6→7` com `I2CR3_SEN=0`.
- **Testes:** concluídos matriz por sensor, alternância `1→2→3→1→2→3` (`6/6`), 3 ciclos na frontal com foto real (`20261224_041920.jpg`), auditoria de permissões/AppOps, auditoria de logs (`0` crashes na janela frontal) e equivalência DEX (`97.113` métodos, `1` diff).
- **PoC isolada (não mergeada):** branch `fix/camera-crash` (`b03dfc8`) mantém `patches/smali/0001-fallback-rear-seamless-zoom-to-ultrawide.patch` e `build/SHA256SUMS.txt` sem merge em `main` por bloqueio de assinatura `testkey` e risco em `MULTI_RECORDING (33)`.
- **Auditoria independente:** `CAMERA-QA-FORENSICS` emitiu `tests/reports/camera-qa-forensics-report.md`.
- **Documentação e diagramas:** criados `README.md`, `CHANGELOG.md`, `docs/{investigation,root-cause-analysis,solution,validation,architecture,test-plan,changelog}.md` e 6 diagramas `.puml` em `docs/diagrams/`.

## [2026-12-27] — Módulo Magisk `camera_ultrawide_fix`, build determinístico e validação real

- **Trunk-Based Development:** branch curta `fix/rear-ultrawide-config` (`5f939d0`) integrada em `main` (`12f2666`). Branch `fix/camera-crash` (`b03dfc8`) mantida isolada apenas como PoC estática.
- **Corrigido:** `patches/resources/camera-feature.ultrawide.xml` (`46c0ae64...`) e patch unificado `patches/resources/camera-feature.ultrawide.patch` adicionando `BACK_WIDE_CAMERA_ID=-1`, `SUPPORT_BACK_DUAL_PORTRAIT=false`, `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT=false` e `SUPPORT_BACK_WIDE_PRO=false` para eliminar o crash `IllegalArgumentException` em `ZoomLensListAdapter.isSelectedChild`.
- **Adicionado (módulo Magisk + XP):** diretório `magisk-module/`, builder determinístico `scripts/build-magisk-module.py`, `build/SHA256SUMS.txt` e suíte `tests/unit/test_magisk_module.py` (`7/7 OK`).
- **Validado no dispositivo:** módulo instalado e testado em `SM-G973F` (`FOTO` traseira `ID 50`, captura EXIF `4032x3024` / `1.80 mm`, frontal `ID 1`, captura EXIF `2944x2208` / `3.30 mm`, `VÍDEO`, `hwparam` zerado e `magisk --install-module` bem-sucedido).
- **Documentado:** criado `docs/magisk-module.md` e atualizados `README.md`, `CHANGELOG.md`, `docs/solution.md`, `docs/validation.md` e `docs/changelog.md`.
- **Atualização `v1.1.0` (vídeo):** corrigido travamento ao gravar vídeo (`tombstone_03..07`, `VIDIOC_S_FMT EINVAL`, `W:32, H:64`, `SIGABRT` em `m_transitState`) causado por `4K60`/`1080p60` na `ID 50`. Desativadas as 4 entradas traseiras `*_60FPS`, `super-vdis`, `seamless-zoom-support`, `hdr10` e `SUPPORT_HYPER_LAPSE_SUPER_STEADY` (`875b68d3...`), adicionada sanitização de preferências `60fps` no `customize.sh`, ampliados os testes unitários (`8/8 OK`) e validada a matriz de gravação 30fps no `SM-G973F`.
