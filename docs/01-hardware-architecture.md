# 01 — Hardware Architecture & USB Topology

This document records the physical silicon and USB/DisplayPort topology observed on the **Baseus BS-OH102 (StarJoy 8-in-1 USB-C Hub)** without opening the aluminum enclosure, combining non-destructive Linux (`Ubuntu 26.04.1 LTS`, kernel `7.0.0-30-generic`), Windows 11 (`10.0.26300`), and macOS `26.6.2` (`MacBook Air 13" M3`, `Darwin 25.6.0`) telemetry with static inspection of the hub's shared SPI flash.

---

## 1. Block Diagram & Bus Partitioning

The Baseus BS-OH102 splits the upstream USB-C cable into four independent physical paths:

1. **USB-C Configuration Channel (`CC1`/`CC2`) & External PD-IN:** Managed by a **VIA Labs `VL103`** 8051-based USB-C PD 3.0 / DisplayPort Alt Mode controller running firmware `138.81.2.38`.
2. **USB 3.2 Gen 2x1 (`10 Gbps`) + USB 2.0 (`480 Mbps`) Data:** Managed by a **VIA Labs `VL822`** hub controller (`rev 06D4`), exposing both SuperSpeed (`2109:0822`) and High-Speed (`2109:2822`) tiers plus an internal USB Billboard device (`2109:8818`) on logical Port 5.
3. **DisplayPort 1.4 Alt Mode (2 High-Speed Lanes, Pin Assignment D):** Routed directly to an integrated **Realtek DP-to-HDMI 2.0b SST converter** (OUI `00:E0:4C`, Device ID `"Dp1.4"`, HW `0x30`, FW `2.0`). Because DP Alt Mode uses Pin Assignment D (2 DP lanes + 2 USB 3.2 lanes), the hub delivers **`4K@60Hz` HDR10 video and `10 Gbps` USB 3.2 Gen 2 simultaneously**.
4. **Shared SPI NOR Flash (`Puya P25Q40H`, 512 KiB, 3.3 V):** Stores firmware for both the `VL822` (`0x00000–0x1FFFF`) and the `VL103` (`0x20000–0x2FFFF`). The Realtek DP-to-HDMI bridge does **not** share this SPI flash (`0x30000–0x7FFFF` is 100% `0xFF`).

---

## 2. Observed USB Device Tree

All five always-on USB functions enumerate simultaneously while driving `3840×2160 @ 59.94 Hz` 10-bit HDR10 video, and a sixth USB function — the **Genesys Logic `05E3:0749` SD/microSD card reader** — enumerates dynamically behind `Terminus FE1.1s` whenever a card is inserted (verified via macOS `26.6.2` `SPUSBHostDataType` and `IOUSBHostDevice`):

| Device | VID:PID | Speed | Role & Observed Descriptor Details |
|---|---|---|---|
| **VIA Labs VL822 (SS)** | `2109:0822` | `10,000 Mb/s` (Gen 2x1) | Primary SuperSpeed hub (`bcdDevice = 0x06D4`, `bcdUSB = 0x0320`; `bmAttributes = 0xE0` Self-Powered at runtime; 73-byte BOS descriptor). Ports 1–3 (`0x0021`/`0x0022`/`0x0023`) feed the 3× external USB-A ports at `5 Gb/s` SuperSpeed; Port 4 (`0x0024`) feeds `AX88179A`. |
| **VIA Labs VL822 (HS)** | `2109:2822` | `480 Mb/s` | Companion USB 2.0 hub (`REV_06D4`, `bcdUSB = 0x0210`). Parent of internal Billboard Port 5 (`0x0015`) and auxiliary USB 2.0 hub Port 4 (`0x0014`). |
| **VIA Labs Billboard** | `2109:8818` | `480 Mb/s` | Internal logical Port 5 of `VL822` (`0x0015`, `bcdUSB = 0x0201`), USB Billboard Class `0x11`, 0 extra endpoints, 81-byte BOS descriptor (`bmConfigured[0] = 0x03`, fixed DP Alt Mode VDO `0x00000005`). Exposes WinUSB vendor control bridge to the shared SPI flash. |
| **ASIX AX88179A** | `0B95:1790` | `5,000 Mb/s` | Gigabit Ethernet controller attached to `VL822` SuperSpeed Port 4 (`0x0024`, `bcdUSB = 0x0320`). Bus-powered (`bmAttributes = 0xA0`, `bMaxPower = 184 mA` ≈ `0.92 W`). Exposes 3 USB configurations: Config 1 (vendor), Config 2 (**CDC-NCM**, default under Linux), Config 3 (CDC-ECM). |
| **Terminus FE1.1s** | `1A40:0101` | `480 Mb/s` | Secondary 4-port USB 2.0 hub attached to `VL822` USB 2.0 Port 4 (`0x0014`, `bcdUSB = 0x0200`, `bmAttributes = 0xE0`, `bMaxPower = 100 mA`, `quirks = 0x4000`). Exists on the PCB to host the SD/TF card reader on downstream Port 3 (`0x00143000`), leaving all 4 SuperSpeed lanes of `VL822` dedicated to the 3× USB-A ports + `AX88179A`. |
| **Genesys Logic SD/TF Reader** | `05E3:0749` | `480 Mb/s` | `"USB3.0 Card Reader"` (`GL3224`-class silicon, `bcdDevice = 0x1539`, `bcdUSB = 0x0210`, `2.5 W / 500 mA`), wired on **USB 2.0 Port 3 of `Terminus FE1.1s` (`0x00143000`)**. Uses **dynamic card-detect enumeration** (completely absent from the USB bus when both slots are empty) and operates strictly **single-LUN** (physically verified in both SD→TF and TF→SD insertion orders: first-inserted card wins; simultaneous SD+TF mounting is not supported). |

---

## 3. VL822 Port 5 & Billboard Surface Notes

Static comparison of the `VL822 06D4` firmware image (`0x02000–0x0A021`) against public VIA Labs hub binaries revealed key internal register semantics:

- **`XDATA 0x7640` / `0x764A` / `0x764B`:** Logical Port 5 control/status registers (`0x764A.0` = connection presence, `0x764A.6` = logical power, `0x764B.0` = state change).
- **`XDATA 0x60A0` / `0x60A2`:** GPIO direction and input registers (`0x60A2.0` maps directly to BOS `bmConfigured[0]` toggling between `0x01` and `0x03`).
- **Important electrical boundary:** Static/simulated execution confirms that `VL822` can assemble Billboard (`2109:8818`) descriptors and proxy SPI control transfers without executing `VL103` code — **provided** board power rails, `RESET#`, USB 2.0 `D+/D-` routing, and SPI bus arbitration remain healthy. Because no public schematic exists for the BS-OH102 PCB, cold-boot availability of `2109:8818` during a `VL103` firmware deadlock is **not electrically guaranteed** without an external 3.3 V SPI clip.

---

## 4. Revision Variance Caveat

Consumer USB-C hubs frequently undergo silent BOM revisions across production batches. All measurements in this repository apply strictly to units matching:

- Parent hub hardware ID `VID_2109&PID_2822&REV_06D4`
- SPI NOR flash JEDEC ID `85 60 13` (`Puya P25Q40H`, 512 KiB)
- `VL103` stock firmware `138.81.2.38` (`SHA-256 fedf2a43c9cf8b8dfbad6e773d9af59e6a5ff7417d53ce0b260d94f615e8fd56`, `CRC-16/USB 0x6111`)

Run `oh102 dump` and `oh102 verify` before assuming compatibility with any other BS-OH102 unit.
