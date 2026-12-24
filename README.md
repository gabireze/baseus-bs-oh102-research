<div align="center">

# Baseus BS-OH102 — Hardware & Firmware Reverse-Engineering Research

**Complete silicon topology, shared 512 KiB SPI NOR flash map, DisplayPort 1.4 / 4K@60Hz HDR10 link characterization, MCS-51 (`8051`) USB-PD firmware analysis, and guarded offline/WinUSB toolkit for the Baseus BS-OH102 (StarJoy 8-in-1 USB-C Hub).**

[![CI](https://github.com/gabireze/baseus-bs-oh102-research/actions/workflows/ci.yml/badge.svg)](https://github.com/gabireze/baseus-bs-oh102-research/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/gabireze/baseus-bs-oh102-research?display_name=tag&sort=semver)](https://github.com/gabireze/baseus-bs-oh102-research/releases)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/runtime%20deps-0%20(stdlib%20only)-brightgreen)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/18635/badge)](https://www.bestpractices.dev/projects/18635)

[Architecture](#hardware-architecture) · [SPI Flash Map](#shared-512-kib-spi-flash-map-puya-p25q40h) · [8051 Findings](#key-8051-firmware-findings-vl103-13881238) · [Quickstart](#installation--quickstart) · [FAQ](#frequently-asked-questions-faq) · [Safety](#flashing-safety-invariants--limits) · [Docs](#technical-documentation)

[![Sponsored by GitAds](https://gitads.dev/v1/ad-serve?source=gabireze%2Fbaseus-bs-oh102-research%40github&report=1)](https://gitads.dev/v1/ad-track?source=gabireze%2Fbaseus-bs-oh102-research%40github)

[![Report](https://gitads.dev/report-ad-flag.svg)](https://gitads.dev/report-ad?source=gabireze%2Fbaseus-bs-oh102-research%40github "Report this sponsored post")

</div>

---

> [!IMPORTANT]
> **Independent Research & Intellectual Property Notice:** This is an independent, non-commercial hardware and firmware research project with **no affiliation** to Baseus, VIA Labs, Realtek, ASIX Electronics, Puya Semiconductor, or Terminus Technology. **Zero proprietary firmware binaries (`.bin`/`.rom`/`.cab`) or vendor datasheets are included.** The project publishes its AI-assisted research and code under the [MIT License](LICENSE).

> [!WARNING]
> **Hardware Flashing Risk — Use Strictly at Your Own Risk:** Reading, erasing, or programming SPI NOR flash on a live USB-C hub (`oh102 flash` / `oh102 restore`) can **permanently brick the device** if power is lost, USB connectivity drops, or your unit uses a different PCB revision, SPI IC, or firmware build. All SPI workflows were physically validated on the **author's own Baseus BS-OH102 unit** (`VL822 06D4` + `VL103 138.81.2.38` + `Puya P25Q40H`), but **no warranty or guarantee is offered for any other unit**. Read [SECURITY.md](SECURITY.md) and [docs/05-spi-flashing-safety.md](docs/05-spi-flashing-safety.md) before touching live hardware.

---

## Share an offline compatibility report

Available from the current source checkout after installation. Release v0.1.6 predates this command. With an existing private image, run locally without a connected hub.

```sh
oh102 report backup.bin --output report.json
```

Omit `--output` for JSON on stdout. The destination must be a new `.json` file. A 32 KiB image produces one `standalone` result. A 512 KiB image produces separate `fw1` and `fw2` results. Review the JSON before sharing. Keep the backup, full `inspect` output, logs and terminal errors private.

| Identity | Interpretation |
| --- | --- |
| `stock_138.81.2.38` | Exact reference firmware match |
| `pd-dp-fixes` and `pd-dp-fixes-15v5w` | Known patched bank in this project |
| `erased` | All bytes are 0xFF, CRC unavailable |
| `invalid_crc` | Integrity check failed. Stop and check your source |
| `unrecognized` | Valid CRC but no known match in this project |

`cave_erased` describes the reserved code area. A match identifies firmware bytes only. Hardware compatibility stays `not_assessed` even on a stock match. Never use this report to authorize a write.

## Help verify the results

The Dock and Research projects share **one physical BS-OH102**. We welcome independent reports, including failures and different revisions. You can participate without writing to a device. Keep backups, logs and identifiers private.

[Report a finding](https://github.com/gabireze/baseus-bs-oh102-research/issues/new/choose) · [Compatibility register](COMPATIBILITY.md) · [AI-assisted methodology](docs/AI-ASSISTED-RESEARCH.md) · [Press kit](PRESS.md) · [Illustrated timeline](https://gabireze.com.br/baseus-bs-oh102-research/press.html#figures)

## Executive Summary

Most consumer USB-C multiport hubs are black boxes combining a USB hub controller, an 8051-class USB Power Delivery (`USB-PD`) microcontroller, a DisplayPort-to-HDMI bridge, and a shared external SPI NOR flash chip with no public schematic or documentation.

This repository documents a complete, reproducible reverse-engineering study of the **Baseus BS-OH102 (StarJoy 8-in-1 USB-C Hub)** performed non-destructively (without opening the enclosure or desoldering chips), together with a **zero-dependency Python toolchain (`oh102`)** for SPI dump inspection, deterministic MCS-51 assembly, offline CPU/PD simulation, reproducible patch generation, and guarded dual-bank WinUSB SPI flashing.

### What This Project Demonstrates

| Domain | Deliverables & Verified Results |
|---|---|
| **Hardware & Bus Topology** | Complete non-destructive identification of all **7 active blocks**: **VIA Labs `VL822` (`06D4`)**, **VIA Labs `VL103` (`138.81.2.38`)**, **Puya `P25Q40H` (`512 KiB`)**, **Realtek `"Dp1.4"` (FW `2.0`)**, **ASIX `AX88179A`**, **Terminus `FE1.1s`**, and **Genesys Logic `05E3:0749`** (dynamic single-LUN SD/TF card reader on `FE1.1s` Port 3). |
| **Shared SPI NOR Flash** | Exact `512 KiB` memory map (`VL822` `0x00000–0x1FFFF`, `VL103` dual-bank `FW1 0x20000–0x27FFF` / `FW2 0x28000–0x2FFFF`, erased `320 KiB` tail), `CRC-16/USB` verification (`0x6111` stock), and `SR1/SR2 = 0x00` status proof. |
| **4K@60Hz HDR10 / Audio Proof** | Physical Linux (`DPCD` / `EDID` / `ELD`) and Windows 11 (`DisplayConfig` / `DXGI` / `NVAPI` / `WASAPI`) proof of simultaneous **DP 1.4 HBR3 × 2 lanes (`11.87 Gbps` / `12.96 Gbps`)** `3840×2160 @ 59.94 Hz YCbCr 4:2:2 10-bit HDR10 PQ / BT.2020`, **LPCM 5.1**, and **10 Gbps USB 3.2 Gen 2**. |
| **8051 Firmware Reverse Engineering** | Identified three concrete USB-PD / DP Alt Mode root causes in stock `VL103 138.81.2.38`: Sink-first DRP policy (`0x18FB`), silent `300 ms` HPD-enable drop gate (`XDATA[0x0070].7` at `0x1451–0x1457`), and stale HPD High in `DP Status Update` (`0x0F46`). |
| **Custom Embedded Toolchain** | Standalone 2-pass MCS-51 assembler (`asm8051`), deterministic 8051 CPU + VL103 PD TX FIFO simulator (`sim8051`), SHA-256-locked deterministic patch builder (`patcher`), and guarded WinUSB SPI engine (`usb_spi`). |
| **Concurrent bandwidth and host validation** | Windows 11 (149.54 MB/s USB + 794.76 Mbps RX) and macOS 26.6.2 (157.24 MB/s USB + 515.99 Mbps RX) with 4K60. [Host evidence and test limits](docs/07-bandwidth-power-and-host-validation.md) covers seven power profiles, sleep, display and audio. |
| **Verification & CI Hygiene** | Offline `pytest` unit, simulation, fault-injection & **SDCC (`sdas8051`) / uCsim (`s51`) differential tests** using synthetic ROMs, plus checks against published telemetry across Linux, Windows & macOS (Python 3.10–3.13), plus automated CI enforcement of zero proprietary binaries. |

---

## Hardware Architecture

```mermaid
flowchart LR
    Host["USB-C Upstream Host<br/>DP 1.4 HBR3 x2 + USB 3.2 Gen2 (10G) + USB 2.0 + CC/PD"]
    PDIn["USB-C PD-IN Port<br/>External Power Adapter"]

    subgraph Baseus["Baseus BS-OH102 (StarJoy 8-in-1 USB-C Hub)"]
        VL103["VIA Labs VL103<br/>USB-C PD 3.0 / DP Alt Mode MCU<br/>8051 · FW 138.81.2.38"]
        SPI["Puya P25Q40H<br/>512 KiB Shared SPI NOR<br/>JEDEC 85 60 13 · 3.3 V"]
        VL822["VIA Labs VL822 (rev 06D4)<br/>USB 3.2 Gen2 (2109:0822)<br/>USB 2.0 (2109:2822)<br/>Billboard Port 5 (2109:8818)"]
        RTK["Realtek DP-to-HDMI 2.0b Bridge<br/>OUI 00:E0:4C · 'Dp1.4'<br/>HW 0x30 · FW 2.0 (SST)"]
        ASIX["ASIX AX88179A<br/>0B95:1790 · 5 Gbps<br/>Gigabit Ethernet (CDC-NCM)"]
        TERM["Terminus FE1.1s<br/>1A40:0101 · 480 Mbps<br/>4-Port USB 2.0 Hub"]
        GL["Genesys Logic SD/TF<br/>05E3:0749 · bcd 0x1539<br/>480 Mbps · Single-LUN"]
    end

    HDMI["HDMI 2.0b Output<br/>4K@60Hz 10-bit HDR10 + LPCM 5.1"]
    RJ45["RJ45 Gigabit Ethernet"]
    USB["3× USB-A (5 Gbps)"]
    SDTF["SD / microSD Slots"]

    Host <-->|"CC1/CC2 (USB-PD 3.0)"| VL103
    PDIn <-->|"Port B PD-IN"| VL103
    Host <-->|"DP 1.4 HBR3 (2 Lanes, Pin D)"| RTK
    Host <-->|"USB 3.2 Gen2 + USB 2.0"| VL822
    VL103 <-->|"SPI 0x20000..0x2FFFF"| SPI
    VL822 <-->|"SPI 0x00000..0x1FFFF<br/>WinUSB Bridge (2109:8818)"| SPI
    VL822 --> ASIX --> RJ45
    VL822 --> USB
    VL822 --> TERM --> GL --> SDTF
    RTK --> HDMI
```

### Verified Silicon & Telemetry Matrix (Author's Unit)

| Subsystem | Identified Silicon | VID:PID / Revision / Signature | Evidence Level |
|---|---|---|---|
| **USB 3.2 / 2.0 Hub** | VIA Labs **VL822** | `2109:0822` (10 Gbps) + `2109:2822` (480 Mbps), `REV_06D4` | Physical + Static |
| **Internal Billboard** | VIA Labs **Billboard** | `2109:8818` (Port 5, Class `0x11`, WinUSB SPI proxy) | Physical + Static |
| **USB-C PD MCU** | VIA Labs **VL103** | MCS-51 (`8051`), FW `138.81.2.38`, `32 KiB`, `CRC-16/USB 0x6111` | Physical + Static + Sim |
| **Shared SPI NOR** | Puya **P25Q40H** | `512 KiB` (4 Mbit), `JEDEC 85 60 13`, `SR1=0x00`, `SR2=0x00` | Physical |
| **DP → HDMI Bridge** | **Realtek** (inferred `RTD2172`-class) | OUI `00:E0:4C`, ID `"Dp1.4"`, HW `0x30`, FW `2.0`, SST, HDCP 1.4/2.3 | Physical (DPCD / Windows); part number inferred, chip marking not read |
| **Gigabit Ethernet** | **ASIX AX88179A** | `0B95:1790`, 5 Gbps, CDC-NCM / vendor (`184 mA`) | Physical |
| **Aux USB 2.0 Hub** | **Terminus FE1.1s** | `1A40:0101`, 480 Mbps (`100 mA`), hosts SD/TF reader on Port 3 | Physical |
| **SD / TF Card Reader** | **Genesys Logic** (`GL3224`-class) | `05E3:0749`, `bcd 0x1539`, `bcdUSB 0x0210`, 480 Mbps (`500 mA`), dynamic card-detect, single-LUN | Physical (macOS `IOUSBHostDevice`) |

---

## Shared 512 KiB SPI Flash Map (`Puya P25Q40H`)

| Offset Range | Size | Owner / Function | `oh102` Write Policy |
|---|---|---|---|
| `0x00000–0x1FFFF` | 128 KiB | VIA `VL822` header, code (`0x02000–0x0A021`), factory block (`0x1F000–0x1F03F`) | **HARD-BLOCKED (read-only)** |
| `0x20000–0x27FFF` | 32 KiB | VIA `VL103` active bank (**`FW1`**), `CRC-16/USB` footer at `0x27FFE–0x27FFF` | Guarded write (`oh102 flash` / `restore`) |
| `0x28000–0x2FFFF` | 32 KiB | VIA `VL103` fallback bank (**`FW2`**), erased `0xFF` from factory | Auto-mirrored verified stock contingency |
| `0x30000–0x7FFFF` | 320 KiB | Erased (`100% 0xFF`) — Realtek bridge does **not** use this SPI flash | **HARD-BLOCKED (read-only)** |

---

## Key 8051 Firmware Findings (`VL103 138.81.2.38`)

Reverse engineering of the `VL103 138.81.2.38` ROM uncovered three subtle USB-C PD 3.0 / DisplayPort Alt Mode behaviors, each addressed with modular, standards-based MCS-51 assembly in [`firmware/vl103_138_81_2_38/`](firmware/vl103_138_81_2_38/README.md):

1. **Sink-First DRP Attach Race (`0x18FB–0x1917` → `drp_source_first`):**
   Stock firmware forces upstream Port A into Sink-first DRP (`0x44=0x04, 0x45=0x03`, `Unattached.SNK`) even after external PD power is negotiated on Port B (`@0x75==0x05`, `0x2F|0x30!=0`). Switching to Source-preferred DRP (`0x44=0x05, 0x45=0x06`, `Unattached.SRC`) while externally powered eliminates unnecessary attach races and reverts cleanly to stock Sink-first when unplugged.
2. **Silent `300 ms` `DP Attention` Drop Gate (`XDATA[0x0070].7` at `0x1451–0x1457` → `dp_hpd_gate_guard`):**
   On detach, `0x3453` clears `XDATA[0x0070].7 = 0`. After `DP Configure`, `0x0F5A` waits `300 ms` (`@0x98 = 0x012C`) before `0x19AB` re-enables `XDATA[0x0070].7 = 1`. Any `DP Attention` flag (`bit 0x1B`) asserted during those `300 ms` is silently cleared by `0x1457`. Holding pending HPD re-assertion in `XDATA[0x2BE2]` until all 5 preconditions hold (`bit 0x38`, `bit 0x25`, `!bit 0x1B`, `XDATA[0x0070].7`, `XDATA[0x2BEB]==0`) prevents silent HPD drops.
3. **Stale HPD High in `DP Status Update` (`0x0F46` → `dp_status_clean_hpd`):**
   In `Source + PD3`, cached `XDATA[0x2944].7 == 1` across hot-replugs can mask the `HPD Low (0x1A) -> HPD High (0x9A)` rising edge. Clearing HPD to `0x1A` strictly when a display is already asserted High (never fabricating a phantom monitor when HDMI is unplugged!) and re-arming `XDATA[0x2BE2]` produces a clean rising edge after `DP Configure`.

### Reproducible Build Profiles (`oh102 build`)

| Profile | Hooks | Code Cave Used | Deterministic Output (`CRC-16/USB` / `SHA-256`) | Scope |
|---|---|---|---|---|
| `pd-dp-fixes` | 5 | `220 B` (`0x7000–0x7240`) | `0x0AF3` / `9263bbd2...86cdc8b` | Pure DRP Source-first + clean `DP Status Update` HPD + `300 ms` HPD-gate guard |
| `pd-dp-fixes-15v5w` | 7 | `332 B` (`0x7000–0x72EF`) | `0x4D49` / `a5814f6f...e69a304b` | All `pd-dp-fixes` modules + 5.0 W hub power reserve for `15.0 V >= 2.60 A` Fixed PDOs |
| `identity-check` | 7 (RO) | `0 B` | `0x6111` / `fedf2a43...5e8fd56` | Read-only verification of stock `SHA-256`, `CRC-16/USB`, erased cave, and hook sites |

---

## Installation & Quickstart

Requires **Python 3.10+** (zero third-party runtime dependencies; `pytest` only for tests).

```bash
git clone https://github.com/gabireze/baseus-bs-oh102-research.git
cd baseus-bs-oh102-research
pip install -e ".[dev]"
pytest -v
```

> [!NOTE]
> All offline tools (`inspect`, `verify`, `build`, `pytest`) run identically on **Linux, macOS, and Windows**. Direct SPI access (`dump`, `flash`, `restore`) uses native Windows `winusb.dll` over the hub's internal Billboard interface (`2109:8818`). Tool portability is not the same as physical hub compatibility: measured host results are listed in [docs/07](docs/07-bandwidth-power-and-host-validation.md).

> [!NOTE]
> **Scope of the "zero proprietary binaries" guarantee:** CI fails if any tracked file (at any depth) has a `.bin`, `.rom`, `.cab`, `.hex`, `.img`, or `.pdf` extension, or is exactly `32 KiB` or `512 KiB` (the size of a `VL103` image or a full SPI dump). This is a strong guard against accidental commits, not a formal proof that no third-party bytes exist anywhere in the repository. Hook-site byte signatures (a few bytes each) appear in the assembly sources so the patcher can verify it is touching the expected stock code.

### Step 1 — Read-Only Double-Verified 512 KiB SPI Backup (Windows)

```bash
oh102 dump --output backups/my-bs-oh102-512k.bin
```

Reads all `524,288` bytes **twice**, checks `JEDEC 85 60 13`, rejects any bit mismatch between pass 1 and pass 2, and prints a full JSON inspection report.

### Step 2 — Offline Inspection & Stock Revision Verification (Any OS)

```bash
oh102 inspect backups/my-bs-oh102-512k.bin
oh102 verify backups/my-bs-oh102-512k.bin --profile pd-dp-fixes
```

<details>
<summary>Example <code>oh102 inspect</code> JSON output (verified Baseus BS-OH102 factory dump)</summary>

```json
{
  "image_type": "spi_flash_512k",
  "size_bytes": 524288,
  "vl103_fw1": {
    "name": "FW1",
    "offset_start": "0x20000",
    "offset_end": "0x27FFF",
    "sha256": "fedf2a43c9cf8b8dfbad6e773d9af59e6a5ff7417d53ce0b260d94f615e8fd56",
    "crc_valid": true,
    "stored_crc16_usb": "0x6111",
    "matches_known_stock_138_81_2_38": true,
    "cave_7000_7ffd_all_ff": true
  },
  "vl103_fw2": {
    "name": "FW2",
    "offset_start": "0x28000",
    "offset_end": "0x2FFFF",
    "is_erased": true
  },
  "dual_bank_status": "single_bank_fw1_only",
  "tail_region": {
    "offset_start": "0x30000",
    "offset_end": "0x7FFFF",
    "all_ff": true
  }
}
```

</details>

### Step 3 — Deterministic Offline Firmware Build (Any OS)

Generates a `32 KiB` image strictly from **your own verified stock dump** (automatically refuses any revision whose `SHA-256` does not match `fedf2a43...` and verifies deterministic output `SHA-256` + `CRC-16/USB`):

```bash
oh102 build --input backups/my-bs-oh102-512k.bin \
    --profile pd-dp-fixes \
    --output build/vl103_pd_dp_fixes.bin \
    --manifest build/manifest.json
```

### Step 4 — Guarded Dual-Bank Flash & Factory Restore (Windows — AT YOUR OWN RISK)

```bash
# 1. Mirror verified stock to FW2 (0x28000..0x2FFFF), then flash target to FW1 (0x20000..0x27FFF)
oh102 flash --backup backups/my-bs-oh102-512k.bin \
    --image build/vl103_pd_dp_fixes.bin \
    --log flash_logs/flash_report.json \
    --i-understand-brick-risk

# 2. Restore original factory VL103 firmware to FW1 (add --clear-fw2 to erase FW2 back to 0xFF)
oh102 restore --backup backups/my-bs-oh102-512k.bin \
    --clear-fw2 \
    --log flash_logs/restore_report.json \
    --i-understand-brick-risk
```

---

## Flashing Safety Invariants & Limits

Every write path in [`src/oh102_re/usb_spi.py`](src/oh102_re/usb_spi.py) enforces seven non-bypassable checks:

1. **Strict USB Device & Parent Match:** Requires `2109:8818` bound to `WINUSB`, interface descriptor `09 04 00 00 00 11`, and parent hub hardware ID containing `VID_2109&PID_2822&REV_06D4`.
2. **Strict SPI Flash & Protection Check:** Requires `JEDEC == 85 60 13` (`Puya P25Q40H`) and `SR1 == 0x00, SR2 == 0x00`.
3. **Hard Address Lock `[0x20000, 0x30000)`:** Refuses any erase or program inside `VL822` (`0x00000–0x1FFFF`) or the unused tail (`0x30000–0x7FFFF`).
4. **Full `512 KiB` Preflight Check:** Verifies live `VL822` bytes match your factory backup and `0x30000–0x7FFFF` is `100% 0xFF` before touching any byte.
5. **Strict Approved-Image SHA-256 Check:** Deterministically rebuilds the authorized profiles (`identity-check`, `pd-dp-fixes`, `pd-dp-fixes-15v5w`) from the verified stock `VL103` slice and requires the target image bytes to match one of those exact SHA-256 digests (arbitrary CRC-valid binaries are rejected).
6. **Dual-Bank `FW2` Stock Contingency First:** Mirrors verified stock `138.81.2.38` into `FW2` (`0x28000–0x2FFFF`) and verifies 100% readback **before** erasing `FW1`.
7. **Per-Sector Verification, Monotonic Transactional Checkpoints, Interruption Safety & Full `512 KiB` Audit:** Protects `--backup` and `--image` against accidental overwrite by `--log`, requires atomic checkpoints (`temp file` + `flush` + `fsync` + `os.replace`) before **every** independent destructive stage transition (`FW2`, `FW1`, optional `FW2` clear), reconciles destination JSON after interrupted `os.replace()` calls so `checkpoint_sequence` is strictly monotonic and never reused within an `operation_id` (preferring a documented gap over reuse on ambiguous disk reads), separates ordinary storage errors (`OSError`) from voluntary `KeyboardInterrupt` (`Ctrl+C`), performs at most one bounded telemetry-only retry if `Ctrl+C` hits final persistence after Stage 4 verification (`hardware_operation_completed: true`, `telemetry_interrupted: true`, `final_audit_status: "passed"`, CLI exit code `130`), allows emergency rollback to proceed even if log storage fails, and runs a complete `512 KiB` readback audit (`ALL_CHECKS_PASSED = true`).

> **Residual Hardware & Recovery Limits:** Dual-bank `FW2` failover protects against interrupted writes or invalid `CRC-16/USB` in `FW1`, **not** against a CRC-valid firmware image that deadlocks after boot, power loss during recovery, or loss of USB Billboard (`2109:8818`) reachability. An external 3.3 V SPI programmer (`CH341A` verified for 3.3 V logic + SOIC-8 test clip) provides a USB-independent hardware recovery path, still subject to the electrical integrity of the PCB, power rails, and SPI flash IC. Neither WinUSB rollback nor external SPI programming is an unconditional guarantee of recovery.

---

## Validation Rigor

| Area | Verification Level | Summary |
|---|---|---|
| Hardware IC, USB, DPCD, EDID, ELD topology | **Physically Verified** | Measured on Ubuntu 26.04.1 LTS Live (`kernel 7.0.0`), Windows 11 & macOS `26.6.2` (Apple M3 — incl. 7th IC `05E3:0749`) |
| Samsung HDMI video and audio | Mixed | Windows 11 on the Legion 5 delivered 4K60 HDR10 and audio after HDMI reconnection. Charging worked, but equivalent battery rates remain unproven. MacBook Air M3 (macOS 26.6.2) delivered 4K60. Active HDR10 remains unconfirmed. Samsung HDMI playback failed in six trials (1937010544). The cause remains open. |
| Concurrent 4K60 + SuperSpeed + 1 Gbps + Sleep + PD A/B | **Physically Verified** | Windows 11 (`149.54 MB/s` + `794.76 Mbps`, 10-min `121/121`, S3 `+560 mWh`) & macOS `26.6.2` (`157.24 MB/s` + `515.99 Mbps` = `~1.774 Gbps`, Sleep/Wake `+113 mAh`, 3-charger PDO tables `100→82 W` / `65→54 W` / `60→49 W` via `IORegistry`) |
| WinUSB SPI transport + dual-bank `FW2` failover | **Physically Verified** | Canary cycle at `0x07F000` (`PP 2.62 ms`, `SE 18.89 ms`) + multiple full `FW1`/`FW2` flash & restore cycles on author's unit |
| `0x18FB` DRP, `0x0F46` HPD Status, `0x1451` `300 ms` gate | **Physically & Statically Verified** | Root causes confirmed in `138.81.2.38` ROM analysis, live behavior, and `Sim8051` |
| Standalone `pd-dp-fixes` & `pd-dp-fixes-15v5w` builds | **Static + `Sim8051` Verified** | Bit-for-bit reproducible against real stock dump + 179 offline `pytest` cases (incl. 96 fault-injection scenarios) |

---

### Sample Size & Evidence Limits

- All physical measurements come from **one** Baseus BS-OH102 unit (`VL822 06D4`, `VL103 138.81.2.38`). Other production batches may differ.
- Repeated-run figures are reported as absolute counts (e.g. `121/121` stability samples, `15` power samples per condition). A pass on one unit shows feasibility, not population-level reliability.
- HDR color fidelity was judged visually and through OS telemetry (`DisplayConfig`, `DXGI`, `NVAPI`), not with an HDMI protocol analyzer or colorimeter.
- The M3 reported `2109:0103` without PD-IN and `057E:2062` on a pre-powered Baseus attach. Its USB-PD menus show available profiles. Actual message order and hub power draw require separate measurement.
- Sanitized primary evidence (EDID, DPCD, OS telemetry, Windows & macOS benchmarks, PDO tables, flash-log summaries) is published in [`evidence/`](evidence/README.md).

---

## Frequently Asked Questions (FAQ)

### What chips are inside the Baseus BS-OH102 (StarJoy 8-in-1)?
Physical USB, DPCD, `IORegistry`, and SPI inspection of the `VL822 REV_06D4` unit identified **seven active blocks**: **VIA Labs `VL822`** (`2109:0822` + `2109:2822` + Billboard `2109:8818`), **VIA Labs `VL103`** (8051 USB-PD MCU, FW `138.81.2.38`), **Puya `P25Q40H`** (`512 KiB` shared SPI NOR flash), **Realtek `"Dp1.4"`** (OUI `00:E0:4C`, HW `0x30`, FW `2.0`, `RTD2172`-class SST DP-to-HDMI 2.0b bridge), **ASIX `AX88179A`** (`0B95:1790` Gigabit Ethernet), **Terminus `FE1.1s`** (`1A40:0101` USB 2.0 hub), and **Genesys Logic `05E3:0749`** (`bcd 0x1539`, `GL3224`-class single-LUN SD/TF card reader attached to `FE1.1s` Port 3 at `480 Mb/s`, dynamically enumerating only when a card is inserted).

### Does the Baseus BS-OH102 support 4K@60Hz 10-bit HDR10 and 10 Gbps USB 3.2 simultaneously?
Yes. Because it negotiates DisplayPort 1.4 **Pin Assignment D** (`HBR3 x 2 lanes` = `12.96 Gbps` payload), it was physically verified driving `3840x2160 @ 59.94 Hz YCbCr 4:2:2 10-bit HDR10 PQ / BT.2020` (`593.41 MHz`, `11.87 Gbps`) + `LPCM 5.1` audio at the same time as `10 Gbps` USB 3.2 Gen 2x1 and Gigabit Ethernet.

### Does the Realtek DP-to-HDMI converter share the 512 KiB Puya P25Q40H SPI flash?
No. Full `512 KiB` readouts prove that `0x30000-0x7FFFF` (`320 KiB`) is `100% 0xFF`. Only `VL822` (`0x00000-0x1FFFF`) and `VL103` (`FW1 0x20000-0x27FFF`, `FW2 0x28000-0x2FFFF`) reside on the `Puya P25Q40H`.

### How can I read the 512 KiB SPI flash of a Baseus BS-OH102 without opening the enclosure?
On Windows, the `VL822`'s internal USB Billboard device (`2109:8818`, Port 5) binds to the inbox `WINUSB` driver and exposes vendor control transfers for SPI `RDID (0x9F)`, `RDSR (0x05)`, `RDSR2 (0x35)`, and `READ (0x03)`. Running `oh102 dump --output backup.bin` performs a read-only double-verified `512 KiB` dump with zero driver installation.

### What firmware bugs were discovered in stock `VL103 138.81.2.38`?
Three behaviors were documented: (1) a Sink-first DRP loop at `0x18FB` that keeps Port A in `Unattached.SNK` even when external PD power is active on Port B; (2) a `300 ms` post-`DP Configure` HPD-enable gate (`XDATA[0x0070].7`) where stock `0x1451-0x1457` silently clears pending `DP Attention` (`bit 0x1B`); and (3) cached HPD High in `DP Status Update` (`0x0F46`) across rapid hot-replugs.

### Does this repository distribute VIA Labs firmware binaries?
No. Zero `.bin`, `.rom`, `.cab`, or vendor `.pdf` files exist in this repository. All tools operate on user-supplied dumps, and the `pytest` suite runs offline on synthetic in-memory ROMs.

---

## Technical Documentation

[Trust boundaries and recovery limits](docs/THREAT_MODEL.md) |
[Contributions and coverage](CONTRIBUTING.md) |
[OpenSSF assessment](docs/OPENSSF.md) |
[Verify a release](SECURITY.md#verifying-releases-from-v016)

1. [01 — Hardware Architecture & USB Topology](docs/01-hardware-architecture.md)
2. [02 — Shared 512 KiB SPI Flash Layout (`Puya P25Q40H`)](docs/02-spi-flash-layout.md)
3. [03 — DisplayPort 1.4 / HDMI 2.0b / HDR10 & Audio Characterization](docs/03-video-and-hdr-analysis.md)
4. [04 — VIA Labs `VL103` (`138.81.2.38`) 8051 Firmware Analysis](docs/04-vl103-8051-analysis.md)
5. [05 — Guarded WinUSB SPI Flashing, Canary Proof & Failure Modes](docs/05-spi-flashing-safety.md)
6. [06 — Specifications, Datasheets & Technical References](docs/06-references.md)
7. [07 — Concurrent Bandwidth, S3 Suspend/Resume & USB-PD Power Surplus Characterization](docs/07-bandwidth-power-and-host-validation.md)
8. [Firmware Assembly Modules (`firmware/vl103_138_81_2_38/`)](firmware/vl103_138_81_2_38/README.md)

---

## Repository Layout

```text
baseus-bs-oh102-research/
├── README.md
├── LICENSE
├── SECURITY.md
├── CONTRIBUTING.md
├── pyproject.toml
├── .github/workflows/
│   ├── ci.yml                     # Python 3.10–3.13 (Ubuntu + Windows) pytest & zero-binary gate
│   └── release.yml                # Automated sdist/wheel + SHA256SUMS + Sigstore attestation on tag
├── docs/                          # Seven technical research monographs
├── firmware/vl103_138_81_2_38/    # Original 8051 assembly modules (zero proprietary binaries)
├── src/oh102_re/
│   ├── constants.py               # Hardware IDs, SPI memory map, stock reference digests
│   ├── crc.py                     # CRC-16/USB & SHA-256 verification
│   ├── spi_analyzer.py            # 512 KiB / 32 KiB dump parser & dual-bank auditor
│   ├── asm8051.py                 # Deterministic two-pass MCS-51 assembler
│   ├── sim8051.py                 # Deterministic 8051 CPU + VL103 PD TX FIFO simulator
│   ├── patcher.py                 # SHA-256-locked deterministic firmware patch builder
│   ├── usb_spi.py                 # Guarded WinUSB SPI dump/flash/restore transport
│   └── cli.py                     # Unified `oh102` command-line interface
└── tests/                         # Offline simulation, safety, differential and host evidence tests
```

## License

Released under the [MIT License](LICENSE).

<!-- GitAds-Verify: 12EE9A8CB49FCAA36929F9C2EA45D834 -->
