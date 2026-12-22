# 05 — Guarded WinUSB SPI Flashing, Canary Proof & Failure Modes

> **CRITICAL DISCLAIMER:** Flashing SPI NOR flash on a live USB-C hub is performed **strictly at your own risk**. While every command and safety mechanism below was physically validated on the author's own Baseus BS-OH102 (`VL822 06D4` + `VL103 138.81.2.38` + `Puya P25Q40H`), no warranty or guarantee is offered for any other unit.

---

## 1. VIA Labs Billboard (`2109:8818`) WinUSB Control Protocol

On Windows, the Baseus BS-OH102 internal USB Billboard device (`USB\VID_2109&PID_8818`, interface descriptor `09 04 00 00 00 11`, bound to the inbox `WINUSB` driver) proxies raw SPI NOR commands to the shared `Puya P25Q40H` via standard USB vendor control transfers (`WinUsb_ControlTransfer`):

| Operation | Direction | 8-Byte USB Setup Packet (Hex) | Data Length | Notes |
|---|---|---|---|---|
| **Read JEDEC ID (`0x9F`)** | IN (`0xC0`) | `c0 c1 9f 00 00 00 04 00` | 4 B | Returns `85 60 13 85` on `Puya P25Q40H` |
| **Read Status Reg 1 (`0x05`)** | IN (`0xC0`) | `c0 c1 05 00 00 00 01 00` | 1 B | `bit 0 = WIP`, `bit 1 = WEL`, `BP0..BP4` |
| **Read Status Reg 2 (`0x35`)** | IN (`0xC0`) | `c0 c1 35 00 00 00 01 00` | 1 B | `SRP1`, `QE`, `CMP` |
| **Read 64 B (`0x03`)** | IN (`0xC0`) | `c0 c4 03 <addr24_be> 40 00` | 64 B | 24-bit big-endian SPI address, 64-byte aligned |
| **Write Enable (`0x06`)** | OUT (`0x40`) | `40 c1 06 00 00 00 00 00` | 0 B | Must be followed by `RDSR` confirming `(SR1 & 0x03) == 0x02` |
| **Sector Erase 4 KiB (`0x20`)** | OUT (`0x40`) | `40 c4 20 <addr24_be> 00 00` | 0 B | Poll `RDSR` until `WIP == 0` |
| **Page Program 64 B (`0x02`)** | OUT (`0x40`) | `40 d4 02 <addr24_be> 40 00` | 64 B | Poll `RDSR` until `WIP == 0` |

---

## 2. Physical Validation — Non-Destructive Canary Cycle (`0x07F000`)

Before touching any firmware bank, the write/erase transport was validated on the author's physical unit inside the completely erased 4 KiB sector at **`0x07F000–0x07FFFF`** (well outside both `VL822` and `VL103`):

| Phase | Measured Result (Physical Hardware) |
|---|---|
| Preflight (`JEDEC` / `SR1` / `SR2` / boundary reads) | `30.78 ms` · `JEDEC = 85 60 13 85`, `SR1 = 0x00`, `SR2 = 0x00`, sector `0x07F000` 4,096/4,096 bytes `0xFF` |
| `WREN (0x06)` → `RDSR (0x05)` | `0.29 ms` · `SR1 = 0x02` (`WEL = 1, WIP = 0`) |
| `Page Program 64 B (0x02)` at `0x07F000` | `2.62 ms` (2 `WIP` polls) · 64/64 bytes readback matched, adjacent `0x07F040` remained `100% 0xFF` |
| `Sector Erase 4 KiB (0x20)` at `0x07F000` | `18.89 ms` (9 `WIP` polls) · 4,096/4,096 bytes restored to `0xFF` |
| Full 512 KiB post-canary readback | `3,277.7 ms` · `SHA-256` 100% bit-for-bit identical to original factory backup |

Subsequent full dual-bank `FW2` stock mirror (`~2.4 s`) and `FW1` write cycles (`~2.5–2.7 s` per bank, plus `~3.3 s` full 512 KiB audit) all passed on attempt #1 with zero retries and zero mutations outside `[0x20000, 0x30000)`.

---

## 3. Hard Safety Invariants in `oh102 flash` / `oh102 restore`

Every write path in [`src/oh102_re/usb_spi.py`](../src/oh102_re/usb_spi.py) enforces seven non-bypassable guards:

1. **Strict Device & Parent Verification:** Requires `2109:8818` bound to `WINUSB`, interface descriptor `09 04 00 00 00 11`, AND parent hub hardware ID containing `VID_2109&PID_2822&REV_06D4`.
2. **Strict Flash Identity & Status Check:** Requires `JEDEC == 85 60 13` (`Puya P25Q40H`) and `SR1 == 0x00, SR2 == 0x00`.
3. **Hard Address Lock `[0x20000, 0x30000)`:** Both `assert_erase_address_allowed()` and `assert_program_address_allowed()` refuse any write to `VL822` (`0x00000–0x1FFFF`) or the unused tail (`0x30000–0x7FFFF`).
4. **Preflight Backup Alignment:** Reads all `524,288` bytes live and verifies that `VL822` (`0x00000–0x1FFFF`) matches the user's verified 512 KiB factory backup and `0x30000–0x7FFFF` is `100% 0xFF`.
5. **Strict Approved-Image SHA-256 Enforcement:** Before erasing or programming any sector, `flash_vl103_guarded()` deterministically rebuilds the approved repository profiles (`identity-check`, `pd-dp-fixes`, `pd-dp-fixes-15v5w`) from the verified stock `VL103` slice and requires an exact SHA-256 match. Arbitrary CRC-valid binaries are rejected.
6. **Dual-Bank `FW2` Stock Mirror First:** Mirrors verified stock `138.81.2.38` (`CRC 0x6111`) into `FW2` (`0x28000–0x2FFFF`) and verifies 100% readback **before** erasing `FW1` (`0x20000–0x27FFF`).
7. **Per-Sector Verification, Monotonic Transactional Checkpoints, Interruption Safety & Full 512 KiB Audit:** Protects input files (`--backup` and `--image`, including equivalent paths and symlinks) from accidental overwrite by `--log`, requires atomic JSON checkpoints (`temp file` + `flush` + `os.fsync` + `os.replace`) before **each** independent destructive stage (`stage2_fw2_stock_mirror`, `stage3_fw1_flash`, and optional `stage3b_fw2_clear`), reconciles the destination JSON file after any failed or interrupted `os.replace()` so `checkpoint_sequence` remains strictly monotonic within the same `operation_id` (advancing when the candidate was already promoted, avoiding artificial jumps when the prior file is intact, and reserving the candidate sequence as a documented gap when disk state is ambiguous), distinguishes ordinary storage failures (`OSError`, recorded in `logging_errors` without blocking emergency rollback) from voluntary `KeyboardInterrupt` (`Ctrl+C`) during intermediate checkpoints (`status: "interrupted"`, CLI exit code `130`), performs at most **one** bounded telemetry-only retry (zero SPI ops) if the first `Ctrl+C` interrupts final persistence after Stage 4 completes (recording `hardware_operation_completed: true`, `telemetry_interrupted: true`, `final_audit_status: "passed"` while still propagating `KeyboardInterrupt`), protects primary exceptions during `finally:` teardown from secondary `Ctrl+C` or disk errors, and reads back the entire 512 KiB flash (`ALL_CHECKS_PASSED = true`). Verified offline across 96 simulated fault-injection scenarios (`before_io`, `before_kbd`, `after_kbd` across `flash`, `restore`, `rollback`, `rollback_ok`); atomic replacement reduces torn-JSON risk on host software interrupts, but does not guarantee durability against host power loss or physical storage failure.

---

## 4. Residual Failure Modes & Recovery

- **Power loss or USB disconnect mid-`FW1` write:** Mitigated (not unconditionally guaranteed) by the `FW2` stock mirror (`VL103` boot ROM falls back to `FW2` on invalid `FW1` CRC-16/USB, provided power rails and flash contents outside `FW1` remain intact).
- **CRC-valid firmware deadlock after boot or loss of Billboard `2109:8818`:** **NOT** mitigated by `FW2` failover or WinUSB restore! If `FW1` has a valid CRC-16/USB but hangs during early initialization, USB-independent recovery requires opening the enclosure and flashing the original 512 KiB backup directly onto the `Puya P25Q40H` SOIC-8 chip using a **3.3 V SPI programmer** (such as a 3.3 V-verified `CH341A` + SOIC-8 test clip and `flashrom`). External SPI recovery is still subject to the electrical integrity of the PCB, power rails, and SPI flash IC.
- **Transient USB 2.0 enumeration glitch after heavy power/mode switching:** If Windows ever reports a transient `VID_0000&PID_0002` descriptor error on the USB 2.0 branch after moving the hub straight from an externally powered session, disconnect **all** cables (upstream host, PD-IN charger, HDMI) for ~10 seconds to fully discharge the hub's rails before reconnecting.
