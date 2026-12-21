# 03 — DisplayPort 1.4 / HDMI 2.0b / HDR10 & Audio Characterization

This document summarizes physical, read-only video and audio measurements of the Baseus BS-OH102's integrated DisplayPort-to-HDMI bridge across both **Linux** (`Ubuntu 26.04.1 LTS Live`, kernel `7.0.0-30-generic`) and **Windows 11** (`10.0.26300`, NVIDIA driver `621.01`).

---

## 1. DPCD Identification of the Realtek Bridge (Linux `/dev/drm_dp_aux*`)

Direct read-only DPCD inspection via DisplayPort AUX channel identified the integrated converter without opening the hub:

| DPCD Field / Address | Observed Value | Interpretation |
|---|---|---|
| Branch IEEE OUI (`0x00500–0x00502`) | `00:E0:4C` | **Realtek Semiconductor** |
| Branch Device ID (`0x00503–0x00508`) | `"Dp1.4"` | DP 1.4 protocol converter (consistent with `RTD2172`-class SST family) |
| Hardware / Firmware Revision | HW `0x30`, FW `2.0` (`0x00510 = 0x28`) | Factory converter firmware |
| Link Rate & Lanes (`0x00100`, `0x00202`) | `HBR3` (`8.1 Gbps/lane`) × `MAX_LANE_COUNT = 2` (`1E 82`, `77/01`) | `12.96 Gbps` effective payload budget (Pin Assignment D) |
| MST / DSC | `MSTM_CAP = 0`, no DSC | Single-Stream Transport (SST) only |
| HDMI Downstream Capabilities | HDMI 2.0b `600 MHz` TMDS, up to `12 bpc` | Full 18 Gbps HDMI 2.0b output |
| Colorimetry SDP (`0x02210`) | `0x08` (`VSC_SDP_EXT_FOR_COLORIMETRY = 1`) | Supports VSC SDP extended colorimetry (BT.2020 / HDR) |
| HDCP 1.4 (`0x68028`) | `0x03` | HDCP 1.4 Repeater supported |
| HDCP 2.2 / 2.3 (`0x6921D`) | `02 00 03` | HDCP 2.2/2.3 Repeater supported |
| CEC Tunneling (`0x03000`) | `0x00` | No HDMI-CEC tunneling over DP AUX |
| HDMI 2.1 FRL / VRR (`0x03050`, `vrr_range`) | `0x00` / `0` | No HDMI 2.1 FRL, no Adaptive-Sync / VRR passthrough |

---

## 2. EDID & Audio ELD Passthrough (Linux)

Tested against both an SDR 4K monitor (`Dell P2725QE`) and an HDR10 4K television (`SAMSUNG SAM7226` with *Input Signal Plus* enabled):

1. **EDID 256-byte integrity:** The Realtek bridge passed all CTA-861 extension blocks through intact:
   - `3840×2160 @ 60 Hz` (`527.85 MHz` / `593.41 MHz`)
   - `HDMI Forum VSDB` (`600 MHz`, `YCbCr 4:2:0` 10/12-bit)
   - `Colorimetry` (`BT.2020 RGB` & `BT.2020 YCC`, `Ext 0x05 = c3 01`)
   - `HDR Static Metadata` (`HDR10 PQ ST.2084` & `HLG`, `Ext 0x06 = 0d 01`)
   - `HDR10+` (`Ext 0x01 = 8b 84 90 01`)
   - *(Note: On Samsung TVs, HDMI ports only advertise `600 MHz` and `BT.2020` in EDID when **Input Signal Plus** is enabled on that HDMI input.)*
2. **Multichannel HDMI Audio (`/proc/asound/card1/eld#0.0`):**
   - `eld_valid = 1`, `connection_type = DisplayPort`, 5 Short Audio Descriptors:
     - **LPCM 6-channel (5.1)** up to `192 kHz / 24-bit`
     - LPCM 2-channel up to `192 kHz / 24-bit`
     - AC-3 (5.1), E-AC-3 / DD+ (7.1), Dolby TrueHD (7.1)

---

## 3. Live 4K@60Hz 10-bit HDR10 & HLG Verification (Windows 11)

Measured via read-only Windows APIs (`DisplayConfig`, `DXGI IDXGIOutput6`, `NVAPI`, `WASAPI`) on the `SAMSUNG` 4K HDR television connected through the Baseus BS-OH102:

| Layer / API | Measured Telemetry |
|---|---|
| `DisplayConfig` (`ADVANCED_COLOR_INFO`) | `3840×2160 @ 59.940 Hz` (`PixelClock = 593.41 MHz`), `Enabled (HDR) = True`, `ColorEncoding = YCBCR422`, `BitsPerColor = 10 bpc` |
| `DXGI` (`IDXGIOutput6::GetDesc1`) | `ColorSpace = DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020` (HDR10 PQ / BT.2020), `10 bpc`, EDID luminance `0.01–1499 nits` |
| `NVAPI` (`NV_HDR_COLOR_DATA` / `CAPABILITIES`) | `Mode = UHDA (HDR10)`, `HdrFmt = YUV422`, `HdrDR = CEA (16–235)`, `HdrBpc = 10bpc`, `ST2084_PQ = True`, `HLG = True` |
| `WASAPI` HDMI Audio | `PCM 2ch 48 kHz` (`16/24-bit`) and `PCM 6ch (5.1) 48 kHz` (`16/24-bit`) verified supported |
| Visual & Playback Check | TV on-screen menu confirmed active HDR badge with accurate, non-washed-out colors; full-screen 4K@60Hz `AV1 10-bit HLG / BT.2020` (`~43.7 Mbps`) played cleanly while all 5 USB devices remained active |

### Bandwidth Calculation (DP 1.4 HBR3 × 2 Lanes, No DSC)

- Available link payload: `2 lanes × 8.1 Gbps × (8/10 8b/10b efficiency) = 12.96 Gbps`
- Measured `3840×2160 @ 59.94 Hz YCbCr 4:2:2 10-bit` stream: `593.41 MHz × 20 bpp = 11.87 Gbps`
- Result: Fits cleanly inside `12.96 Gbps` without DSC while keeping the remaining two high-speed USB-C lanes free for `10 Gbps` USB 3.2 Gen 2.
