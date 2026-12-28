# Plano de Testes (Pós-Reparo Físico e Regressão)

Este plano serve para revalidar o `SM-G973F` caso os módulos traseiros / cabo flex / trilhas I2C sejam reparados ou inspecionados em bancada.

## Pré-condições

1. Liberar espaço em `/data` (atual `99%–100%`) antes de testes de foto/vídeo contínuos.
2. Registrar `hwparam` inicial (`rear_hwparam`, `rear2_hwparam`, `rear3_hwparam`, `front_hwparam`), `tombstone` count e PID do `provider@4.0-service`.
3. Manter `SamsungCamera.apk` original (`3a957816...`) e não alterar `/system` ou `/vendor`.

## Casos de Teste

1. **Saúde I2C de boot e inicialização:** confirmar ausência de `SDA line : LOW, SCL line : LOW`, `tx timeout` e `-121` em `10860000.hsi2c` e `10890000.hsi2c` no `dmesg`; confirmar `I2CR_SEN` e `I2CR3_AF` sem incremento após 5 aberturas.
2. **Abertura padrão traseira (`ID 20`):** `am start -W -n com.sec.android.app.camera/.Camera`, confirmar preview ao vivo e ausência de diálogo `"Erro na câmera."`.
3. **Captura multi-lente:** fotografar em `0.5x` (`S5K3P9`), `1x` (`SAK2L4`, `4.32 mm`), `2x` (`S5K3M3`, `6.00 mm`) e frontal (`S5K3J1`, `3.30 mm`); validar distância focal e dimensões no EXIF.
4. **Alternância e modos críticos:** alternar `5` vezes entre traseira/frontal e lentes; testar `PHOTO`, `VIDEO`, `NIGHT`, `PRO`, `LIVE_FOCUS` e `MULTI_RECORDING`.
5. **Ciclo de vida:** `HOME`/resume, troca de app, rotação, bloqueio/desbloqueio de tela, verificando ausência de novos tombstones em `/data/tombstones/` e estabilidade do PID do `provider@4.0-service`.
6. **Permissões (em ambiente controlado):** revogar e reconceder `CAMERA` e `RECORD_AUDIO`, validando diálogo de solicitação e ausência de crash.
7. **Estabilidade prolongada (*soak test*):** 20 ciclos frios + 5 min de gravação de vídeo, monitorando `TOTAL PSS`, `RSS`, threads e contadores `hwparam`.
8. **Auditoria de logs:** verificar `0` `FATAL EXCEPTION`, `0` `SIGSEGV/SIGABRT`, `0` `ANR`, `0` `am_crash (-5)` e classificar avisos residuais (`jsqz_hal`, `PIPE_VRA`, `notifyError`).
