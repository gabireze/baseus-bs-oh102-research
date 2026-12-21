# 06 — Specifications, Datasheets & Technical References

All hardware characterization, SPI flash mapping, 8051 analysis, WinUSB SPI transport, simulator, and test suites in this repository are original research performed on the Baseus BS-OH102. The external standards, silicon datasheets, and open-source specifications below were consulted during analysis.

---

## 1. Silicon Datasheets & Hardware Documentation

- **VIA Labs `VL103` Product Page:** <https://www.via-labs.com/product_show.php?id=99>
- **VIA Labs `VL822` Product Page:** <https://www.via-labs.com/product_show.php?id=92>
- **VIA Labs `VL103-Q4` Datasheet (public mirror):** <https://datasheet.lcsc.com/lcsc/2410121546_VIA-Labs-VL103-Q4_C209758.pdf>
- **VIA Labs `VL822-Q8` Datasheet (public mirror):** <https://datasheet4u.com/pdf/1544467/VL822-Q8.pdf>
- **Puya Semiconductor `P25Q40H` SPI NOR Flash Datasheet (V2.0):** <https://www.puyasemi.com/download_path/%E6%95%B0%E6%8D%AE%E6%89%8B%E5%86%8C/Flash/P25Q40H_20H_10H_05H_Datasheet_V2.0.pdf> — opcodes `RDID (0x9F)`, `RDSR (0x05)`, `RDSR2 (0x35)`, `WREN (0x06)`, `PP (0x02)`, `SE 4 KiB (0x20)`, and status register protection bits.
- **Baseus StarJoy / JoyStar 8-in-1 Product Reference:** <https://www.baseus.com/products/joystar-8-in-1-usb-c-hub>

## 2. USB-IF & DisplayPort Standards

- **USB Power Delivery Specification R3.2 v1.1:** <https://www.usb.org/documents> (SinkTxNG / SinkTxOK collision avoidance, DRP role policy, Structured VDMs, `Discover Identity`, `DR_SWAP`).
- **USB PD3 Compliance Test Specification (CTS r1.4 V5):** <https://www.usb.org/sites/default/files/USB%20PD3%20CTS%20r1.4%20V5_OR.pdf>
- **VESA DisplayPort Alt Mode over USB Type-C Standard:** Pin Assignment D (2 DP 1.4 lanes + 2 USB 3.2 lanes), `DP Status Update`, `DP Configure`, and `DP Attention` HPD signaling.

## 3. Open-Source `fwupd` (VLI Plugin) & Shared SPI Architecture

- **`fwupd` VIA Labs (`vli`) Plugin Source (read-only reference):**
  - `fu-vli-pd-common.c`: <https://github.com/fwupd/fwupd/blob/main/plugins/vli/fu-vli-pd-common.c>
  - `fu-vli-pd-device.c`: <https://github.com/fwupd/fwupd/blob/main/plugins/vli/fu-vli-pd-device.c>
  - `fu-vli-usbhub-device.c`: <https://github.com/fwupd/fwupd/blob/main/plugins/vli/fu-vli-usbhub-device.c>
  - `fu-vli-usbhub-pd-device.c`: <https://github.com/fwupd/fwupd/blob/main/plugins/vli/fu-vli-usbhub-pd-device.c>
- **`fwupd` Issue #2940 (VIA Labs `VL103` dual-bank `FW1 0x20000` / `FW2 0x28000` failover specification):** <https://github.com/fwupd/fwupd/issues/2940>
- **`fwupd` Issue #2523 (Shared SPI update architecture between `VL817`/`VL822` and `VL103`):** <https://github.com/fwupd/fwupd/issues/2523>
- **Comparative `VL822` USB Billboard surface notes (`asus-pg42uq-firmware-re`):** <https://github.com/schlarpc/asus-pg42uq-firmware-re/blob/main/usb_surface.md>

## 4. Linux Kernel & Windows Platform APIs

- **Linux Kernel USB-PD & Hub Headers:**
  - `include/linux/usb/pd.h`: <https://github.com/torvalds/linux/blob/master/include/linux/usb/pd.h>
  - `include/linux/usb/pd_vdo.h`: <https://github.com/torvalds/linux/blob/master/include/linux/usb/pd_vdo.h>
  - `include/uapi/linux/usb/ch11.h`: <https://github.com/torvalds/linux/blob/master/include/uapi/linux/usb/ch11.h>
- **Microsoft Learn — WinUSB Control Transfers:**
  - `WinUsb_ControlTransfer`: <https://learn.microsoft.com/en-us/windows/win32/api/winusb/nf-winusb-winusb_controltransfer>
  - `_URB_CONTROL_TRANSFER`: <https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/usb/ns-usb-_urb_control_transfer>
