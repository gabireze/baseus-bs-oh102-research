# 02 — Shared 512 KiB SPI Flash Layout (`Puya P25Q40H`)

The Baseus BS-OH102 stores firmware for both VIA Labs controllers (`VL822` and `VL103`) on a single external 4 Mbit (512 KiB, 3.3 V) **Puya `P25Q40H`** SPI NOR flash chip (`JEDEC 85 60 13`).

---

## 1. Physical Memory Map

| Address Range | Size | Content | CRC / Verification |
|---|---|---|---|
| `0x00000–0x01FFF` | 8 KiB | VIA Labs SPI header & boot metadata | Owned by `VL822` |
| `0x02000–0x0A021` | ~32 KiB | `VL822 06D4` USB 3.2/2.0 hub & Billboard firmware | Owned by `VL822` |
| `0x0A022–0x1EFFF` | ~84 KiB | Erased (`0xFF`) padding inside `VL822` partition | Owned by `VL822` |
| `0x1F000–0x1F03F` | 64 B | VIA factory configuration block | Owned by `VL822` |
| `0x1F040–0x1FFFF` | ~4 KiB | Erased (`0xFF`) | Owned by `VL822` |
| **`0x20000–0x27FFF`** | **32 KiB** | **`VL103` Active Bank (`FW1`)** — FW `138.81.2.38` | `CRC-16/USB` at `0x27FFE–0x27FFF` (`0x6111` stock) |
| **`0x28000–0x2FFFF`** | **32 KiB** | **`VL103` Fallback Bank (`FW2`)** — `100% 0xFF` from factory | Checked by `VL103` boot ROM if `FW1` CRC fails |
| `0x30000–0x7FFFF` | 320 KiB | Completely erased (`100% 0xFF`) | Unused (Realtek DP bridge uses separate storage/ROM) |

---

## 2. `VL103` 32 KiB Image Geometry & `CRC-16/USB`

Each `VL103` firmware bank (`FW1` or `FW2`) is exactly `32,768` bytes (`0x8000`):

- **`0x0000–0x6FFF`:** Active MCS-51 (`8051`) firmware code and constant tables (`138.81.2.38`).
- **`0x7000–0x7FFD`:** `4,094` bytes of erased `0xFF` code cave in the stock `138.81.2.38` image.
- **`0x7FFE–0x7FFF`:** Little-endian 16-bit **`CRC-16/USB`** checksum computed across bytes `[0x0000:0x7FFE]`:
  - Polynomial: `0x8005` (reflected `0xA001`)
  - Initial value: `0xFFFF`
  - Final XOR: `0xFFFF`
  - Standard check vector (`b"123456789"`): `0xB4C8`
  - Stock `138.81.2.38` footer: `0x6111` (bytes `11 61` at `0x7FFE–0x7FFF`)

---

## 3. Dual-Bank Failover (`FW1` / `FW2`)

As documented by VIA Labs engineers in [`fwupd/fwupd#2940`](https://github.com/fwupd/fwupd/issues/2940), the `VL103` boot ROM supports dual-bank failover on shared SPI flash:

1. On reset/power-on, the `VL103` boot ROM reads `FW1` (`0x20000–0x27FFF`) and validates its `CRC-16/USB` footer.
2. If `FW1` has a corrupted/erased `CRC-16/USB` (for example, due to a power drop mid-erase or mid-program), the boot ROM automatically falls back to **`FW2` (`0x28000–0x2FFFF`)**.
3. Because the Baseus BS-OH102 ships with `FW2` completely erased (`0xFF`), **mirroring the verified stock `138.81.2.38` image into `FW2` before ever erasing `FW1`** establishes a hardware-level safety net against interrupted writes.

> **Important limitation:** Dual-bank `FW2` failover only triggers on **invalid CRC-16/USB** in `FW1`. If a flashed `FW1` image has a valid CRC-16/USB but hangs in software after boot, the boot ROM will still load `FW1`.

---

## 4. `Puya P25Q40H` Protection Registers (`SR1` / `SR2`)

Physical readouts via the VIA Billboard WinUSB bridge (`RDSR 0x05` and `RDSR2 0x35`) on the author's unit confirmed:

- **`JEDEC ID (0x9F)`:** `85 60 13 85` (Puya Semiconductor `0x85`, memory type `0x60`, capacity `0x13` = 4 Mbit / 512 KiB).
- **`SR1 = 0x00`:** `WIP = 0`, `WEL = 0`, `BP0..BP4 = 0`, `SRP0 = 0` (no sector write-protection bits active).
- **`SR2 = 0x00`:** `SRP1 = 0`, `QE = 0`, `CMP = 0` (no complement lock or OTP status lock active).

The `oh102 flash` and `oh102 restore` workflows explicitly verify `JEDEC == 85 60 13`, `SR1 == 0x00`, and `SR2 == 0x00` before performing any write operation.
