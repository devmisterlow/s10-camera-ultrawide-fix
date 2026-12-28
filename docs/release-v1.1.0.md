# S10 Camera Ultrawide Fallback — `v1.1.0`

Módulo Magisk flashável (**pronto para uso**) para permitir abrir, fotografar, alternar lentes e gravar vídeo normalmente no aplicativo original **Samsung Câmera (`com.sec.android.app.camera` `12.0.01.85`)** em um **Samsung Galaxy S10 (`SM-G973F` / `beyond1`, Android 12 / One UI 4.1 `G973FXXUGHVJ5`)** afetado por falha elétrica/I2C nos sensores traseiros principal (`ID 0` / `SAK2L4`) e teleobjetiva (`ID 52` / `AK737x`).

## 📦 Arquivo pronto para instalar

- **[`camera_ultrawide_fix-v1.1.0.zip`](https://github.com/devmisterlow/s10-camera-ultrawide-fix/releases/download/v1.1.0/camera_ultrawide_fix-v1.1.0.zip)** (`5321 bytes`)
  - **SHA-256:** `2d2928d72c285dec115ccd759b2ac3380b54e1054500aa6cf8df8f1cf92c26e2`
- **`SHA256SUMS.txt`** — manifesto de integridade completo (`camera-feature.xml` original, corrigido e ZIP).

## 🚀 Instalação rápida

1. Baixe `camera_ultrawide_fix-v1.1.0.zip`.
2. Abra o **Magisk → Módulos → Instalar do armazenamento**.
3. Selecione `camera_ultrawide_fix-v1.1.0.zip` e aguarde concluir (`Done`).
4. Reinicie o aparelho.

*(Sem modificar `/system`, `/vendor` nem a assinatura de `SamsungCamera.apk`. 100% reversível pelo próprio Magisk.)*

## ✅ O que foi incluído / corrigido nesta versão

- **Redirecionamento lógico seguro** via Magic Mount em `/system/cameradata/camera-feature.xml` (`875b68d3...`):
  - `SUPPORT_SEAMLESS_ZOOM=false` (evita abrir o ID lógico `20` com sensores defeituosos)
  - `BACK_NORMAL_CAMERA_ID=50` (ultra-wide saudável `S5K3P9`)
  - `BACK_WIDE_CAMERA_ID=-1` e `BACK_TELE_CAMERA_ID=-1` (corrige o crash `IllegalArgumentException` em `ZoomLensListAdapter.isSelectedChild`)
  - `SUPPORT_BACK_DUAL_PORTRAIT=false`, `SUPPORT_BACK_WIDE_NORMAL_DUAL_PORTRAIT=false`, `SUPPORT_BACK_WIDE_PRO=false`
- **Correção do travamento ao gravar vídeo (`SIGABRT` em `ExynosCamera::m_transitState`):**
  - Desativadas as 4 resoluções traseiras `*_60FPS` (`3840x2160_60FPS`, `1920x1080_60FPS`, `3840x1644_60FPS`, `1920x824_60FPS`), `super-vdis`, `seamless-zoom-support`, `hdr10` e `SUPPORT_HYPER_LAPSE_SUPER_STEADY`.
  - Sanitização automática no `customize.sh` de preferências antigas `83`/`42`/`122`/`125` (60fps) → `13` (`1080p30`) em `com.sec.android.app.camera_preferences.xml`, evitando restauração via `DimController.restoreDim`.
- **Verificação:**
  - `python3 -m unittest discover -s tests/unit -v`: **8/8 OK**.
  - Validado em `SM-G973F`: foto traseira (`ID 50`, `4032x3024`, `1.80 mm`), foto frontal (`ID 1`, `2944x2208`, `3.30 mm`), alternância traseira ↔ frontal e gravação `3840x2160@30`, `2288x1080@30`, `1920x1080@30`, `1440x1440@30`, `1280x720@30` e frontal `1920x1080@30`.

## ⚠️ Aviso importante

Este módulo **não repara hardware**: os sensores `0` (`SAK2L4`) e `52` (`AK737x`/`S5K3M3`) continuam inoperantes até inspeção/reparo físico (ou descarte de kernel customizado). A lente ultra-wide (`50`) possui foco fixo (`1.80 mm`, `f/2.2`).
