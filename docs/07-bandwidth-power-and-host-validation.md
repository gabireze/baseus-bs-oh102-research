# 07 — Concurrent Bandwidth, S3 Suspend/Resume & USB-PD Power Surplus Characterization

This monograph documents physical, passive OS-level measurements of the **Baseus BS-OH102 (StarJoy 8-in-1)** operating under simultaneous **4K@60Hz DisplayPort Alt Mode (Pin Assignment D)**, **USB 3.2 SuperSpeed mass storage**, **ASIX `AX88179A` Gigabit Ethernet**, **Windows 11 S3 Suspend/Resume**, and **100 W USB-PD pass-through** on a high-draw laptop (`Lenovo Legion 5 15IAH7H`, Windows 11 Pro `10.0.26300`, NVIDIA RTX 3060 Laptop GPU).

> **Measurement Discipline:** All metrics below were captured using passive read-only Windows OS APIs (`DisplayConfig`, `Get-PnpDevice`, `Get-NetAdapter`, `Get-Volume`, WMI `BatteryStatus`, `Get-WinEvent`, and read-only sequential volume reads with `0 bytes` written). No USB-PD CC wire analyzer was attached, so power measurements reflect OS-reported battery net charge/discharge rate (`mW`), not total negotiated USB-PD contract wattage.

---

## 1. Concurrent DP 1.4 (`4K@60Hz`) + `VL822` SuperSpeed + `ASIX AX88179A` Gigabit Ethernet

Because the Baseus BS-OH102 negotiates **DisplayPort 1.4 Pin Assignment D** (`2` high-speed lanes for `HBR3` video = `12.96 Gbps` payload, leaving `2` high-speed lanes for `VL822` USB 3.2 Gen 2), external storage and Gigabit Ethernet share the `VL822` SuperSpeed upstream link without contending with the `4K@60Hz` video stream.

### Sequential USB Read + Concurrent HTTPS Over Gigabit Ethernet

Measured using read-only sequential reads across three fixed offsets (`1024 / 1280 / 1536 MiB`, `256 MiB` each) on a SanDisk USB 3.2 Gen 1 flash drive paired with memory-discarded HTTPS transfers over `ASIX AX88179A` (`1 Gbps` full duplex):

| Test Condition | USB 3.2 Read Throughput | Concurrent Ethernet Throughput | Combined Data Rate | HDMI `4K@60Hz` Status | Read / Net Errors |
|---|---:|---:|---:|---|---|
| **No HDMI, No PD-IN (USB solo)** | `147.68 MB/s` | — | `1.18 Gbps` | Disconnected | `0` / `0` |
| **No HDMI, No PD-IN (USB + Ethernet)** | `149.53 MB/s` | `773.50 Mbps` | `1.97 Gbps` | Disconnected | `0` / `0` |
| **4K60 HDMI + 100 W PD-IN (USB solo)** | `148.78 MB/s` | — | `1.19 Gbps` | `3840×2160 @ 59.94 Hz` (`26/26`) | `0` / `0` |
| **4K60 HDMI + 100 W PD-IN (USB + Ethernet)** | **`149.54 MB/s`** | **`794.76 Mbps`** | **`~1.99 Gbps`** | **`3840×2160 @ 59.94 Hz` (`26/26`)** | **`0` / `0`** |

**Key Hardware Findings:**
1. **No SuperSpeed bottleneck under 4K60 HDMI:** Enabling `3840×2160 @ 59.94 Hz` over the Realtek `"Dp1.4"` bridge alongside `~795 Mbps` Gigabit Ethernet caused **zero measurable degradation** in sequential USB 3.2 read speed (`148.78 MB/s` solo vs `149.54 MB/s` concurrent).
2. **All three external USB-A ports route through SuperSpeed (`2109:0822`):** Verified physically across all three external USB-A ports (`VID_2109&PID_0822`; one port initially trained on USB 2.0 `PID_2822` and moved to `PID_0822` on reinsertion).
3. **Ethernet stability with and without PD-IN:** `1 Gbps` full duplex held across `20/20` samples and `120/120` ICMP pings per phase (`0` RX/TX errors or discards).
4. **10-minute stability soak (`121` samples at 5 s intervals):** Continuous `3840×2160 @ 59.94 Hz` (`DELL P2725QE`), `1 Gbps` Ethernet (`121/121` gateway pings), SuperSpeed USB enumeration (`PID_0822`), `0` PnP errors, `0` network errors/discards, and `0` unexpected disk writes.

---

## 2. Display Modes & Dynamic Samsung EDID Hot-Plug Behavior

In addition to `Dell P2725QE` (`3840×2160 @ 59.94 Hz`, `SDR`, `8 bpc`, `YCbCr 4:2:2`) and Linux DPCD characterization in [docs/03-video-and-hdr-analysis.md](03-video-and-hdr-analysis.md), Windows 11 `DisplayConfig` telemetry on a Samsung 4K HDR TV (`Input Signal Plus` ON) recorded an interesting EDID hot-plug transition through the Realtek `"Dp1.4"` bridge:

| Capture Stage | Reported Monitor EDID | Active Mode | Color Encoding / Depth | `DisplayConfig` HDR Status | HDMI Audio Endpoint |
|---|---|---|---|---|---|
| **Initial attach** | `SAM7222` | `3840×2160 @ 60.00 Hz` | `YCbCr 4:2:0`, `8 bpc` | `supported = True`, `enabled = False` | `SAMSUNG (NVIDIA HD Audio)` `OK` |
| **After HDMI cable replug** | **`SAM7226`** | **`3840×2160 @ 59.94 Hz`** | **`YCbCr 4:2:2`, `10 bpc`** | **`supported = True`, `enabled = True`** (`240 nits` SDR white) | `SAMSUNG (NVIDIA HD Audio)` `OK` (playback confirmed) |

Both captures kept all 5 hub USB PnP nodes (`VL822` SS/HS, `Billboard 2109:8818`, `ASIX AX88179`, `Terminus FE1.1s`) `OK`.

---

## 3. Windows 11 S3 Suspend & Resume Across the Full Hub Tree

With the hub loaded by **4K60 HDMI (`DELL P2725QE`) + `1 Gbps` Ethernet + `exFAT` USB 3.2 flash drive + Baseus 100 W PD-IN**, Windows entered and exited a real S3 sleep state confirmed via System Event Log (`Kernel-Power ID 42` -> ~70 s suspended -> `Kernel-Power ID 107` and `Power-Troubleshooter ID 1` waking via `USB4 Host Router`):

| Subsystem | Before S3 Suspend | After Wake (~70 s Suspended) | Outcome |
|---|---|---|---|
| **Hub + Storage PnP Tree** | `6/6 OK` (`VL822` SS/HS, `Billboard`, `ASIX`, `Terminus`, `USBSTOR`) | `6/6 OK` (identical 6 devices) | **PASS** |
| **4K60 Display (`DELL P2725QE`)** | Active, `3840×2160 @ 59 Hz` | Active, `3840×2160 @ 59 Hz` | **PASS** |
| **Gigabit Ethernet (`ASIX AX88179`)** | `Up`, `1 Gbps`, IPv4 OK, `0` RX errors, ping `1.1.1.1` OK | `Up`, `1 Gbps`, IPv4 OK, `0` RX errors, ping `1.1.1.1` OK | **PASS** |
| **USB 3.2 Storage (`exFAT`)** | Mounted, `Healthy` | Mounted, `Healthy`, root directory readable | **PASS** |
| **Host Battery State** | `PowerOnline = True`, `68%` (`38,100 mWh`) | `PowerOnline = True`, **`69%` (`38,660 mWh`, `+560 mWh`)** | **PASS (+charged)** |

---

## 4. Interpreting OS Battery `ChargeRate` Under USB-PD Pass-Through (Controlled A/B Study)

A common pitfall when benchmarking USB-C hubs on high-wattage laptops is mistaking Windows `BatteryStatus.ChargeRate` for the total USB-PD power delivered by the hub. On a gaming laptop (`Lenovo Legion 5 15IAH7H`, normally shipped with a `300 W` DC adapter), an active `100 W` USB-C PD source powers the motherboard first and only routes the **residual surplus** into the battery.

Controlled A/B measurements using the same **Baseus 100 W GaN (`CCXFK100CE`)** adapter (`15` samples / `30 s` each, `Lenovo` conservation mode ruled out via `powercfg /batteryreport` showing `100%` charges):

| Configuration | Thermal / Power State | `PowerOnline` / `Charging` | OS Battery `ChargeRate` (Mean / Range) | Observed Capacity Delta |
|---|---|---|---|---|
| **Unplugged baseline** | Performance (`SmartFanMode = 3`) | `False` / `False` | Discharging **`-62.71 W`** | Discharging |
| **Direct to laptop USB-C (no hub)** | Performance (`SmartFanMode = 3`) | `15/15` / `15/15` | **`+1.20 W`** (`0–1.92 W`) | `0 mWh` (30 s) |
| **Via Baseus BS-OH102 PD-IN** | Performance (`SmartFanMode = 3`) | `15/15` / `15/15` | **`+0.37 W`** (`0–1.79 W`) | `0 mWh` (30 s) |
| **Via Baseus BS-OH102 PD-IN** | Quiet (`Fn+Q` blue LED) | `15/15` / `15/15` | **`+1.24 W`** (`1.23–1.33 W`, steady) | `0 mWh` (30 s) |
| **Via hub + Samsung 4K60 HDR TV** | Quiet (internal panel off) | `True` / `True` | **`+2.40 W` to `+3.03 W`** | Charging |
| **Via hub during S3 Suspend (~70 s)** | S3 Sleep | `True` / `True` | Substantial sleep charge surplus | **`+560 mWh` (`68% → 69%`)** |

**Methodological Takeaway:**
- The hub's internal draw + `VL103` power reserve reduces active-use battery surplus by roughly `~0.8 W` under heavy laptop load (`1.20 W` direct vs `0.37 W` via hub in Performance mode), while lowering host thermal draw to Quiet mode immediately restores steady **`1.24 W`** (matching direct plug-in).
- Turning off the laptop's internal panel raises surplus to **`2.40–3.03 W`**, and entering S3 sleep shifts power directly into the battery (**`+560 mWh`** in ~70 seconds).
- Researchers evaluating USB-PD pass-through hubs should always measure **direct vs. hub A/B** and **active vs. sleep** states—or attach an inline USB-PD analyzer—rather than inferring USB-PD contract failures from active-use battery `ChargeRate` alone.

---

## 5. macOS `26.6.2` (Apple Silicon M3) Validation: Exact USB-PD PDO Tables, `1.774 Gbps` Concurrent Load, Sleep/Wake & HDMI Audio Caveat

To complement Windows 11 telemetry—which does not expose raw negotiated USB-PD PDO menus—we ran a full passive validation campaign on a **MacBook Air 13-inch M3 (`Mac15,12`, `MXCR3LL/A`, Apple M3 8-core, 16 GB RAM, `macOS 26.6.2` build `25G83`, `Darwin 25.6.0`)** with the unit running `V7-SF-HPD2` (`CRC 0x2076`, which shares the exact `15.0 V >= 2.60 A` `5.0 W` power-reserve patch module used in `pd-dp-fixes-15v5w`). Sanitized JSON captures are in [`evidence/macos_01_*.json`..`macos_05_*.json`](../evidence/README.md).

### A. Live `AppleSmartBattery.UsbHvcMenu` PDO Characterization Across Three Chargers

| Charger (`SOP`) | Direct on Mac | Via Hub (`VL103` w/ `15 V` `5 W` patch) | `15.0 V` Direct → Hub | `20.0 V` Direct → Hub (Stock Reserve) |
|---|---|---|---|---|
| **Baseus 100 W (`CCXFK100CE`)** | `100 W` (`20 V @ 5.00 A`) | **`82 W`** (`20 V @ 4.10 A`, `SystemPowerIn = 40.78–41.08 W`) | `3.00 A` (`45 W`) → **`2.67 A` (`40.05 W`, −5 W)** | `5.00 A` → **`4.10 A`** *(−18 W stock)* |
| **Dell 65 W (`LA65NM190`, `0x413C`)** | `65 W` (`20 V @ 3.25 A`) | **`54 W`** (`20 V @ 2.70 A`, hot-swap zero drop) | `3.00 A` (`45 W`) → **`2.67 A` (`40.05 W`, −5 W)** | `3.25 A` → **`2.70 A`** *(−11 W stock)* |
| **Nintendo OEM 60 W (`0x057E:0x206B`)** | `60 W` (`20 V @ 3.00 A`) | **`49 W`** (`20 V @ 2.45 A`) | `3.00 A` (`45 W`) → **`2.67 A` (`40.05 W`, −5 W)** | `3.00 A` → **`2.45 A`** *(−11 W stock)* |

**Key PD Findings (`Physically Verified`):**
1. **Stock `VL103 138.81.2.38` reserve scaling revealed:** On unmodified rails (`5/9/12/20 V`), stock `VL103 138.81.2.38` deducts **`18 W`** from `100 W` adapters (`100 → 82 W`) and **`11 W`** from `60–65 W` adapters (`65 → 54 W`, `60 → 49 W`).
2. **Direct silicon verification of the `5.0 W` `15.0 V` reserve patch:** Across all three chargers (`100 W`, `65 W`, `60 W`), `15.0 V` advertised exactly **`2,670 mA` (`40.05 W`)** instead of stock `1,800 mA` (`27 W`) or `2,260 mA` (`34 W`).
3. **Live `SOP Discover Identity` & HPD cleanliness (`IOPortTransportStateCC` / `IOPortTransportStateDisplayPort`):** Bus-powered mode reported `0x2109:0x0103` (stock VIA Labs `VL103`); pre-powered `100 W` cold attach reported `0x057E:0x2062` (accepted cleanly by macOS 26); and with HDMI unplugged, `HPDAsserted = False` and `DP Active = False` (no phantom display).

### B. macOS Concurrent Load (`4K@60Hz HBR3 × 2` + USB 3.2 + Gigabit Ethernet), Sleep/Wake & SD/TF Reader

- **All 3× USB-A ports at `5 Gb/s`:** Verified individually on distinct `VL822` downstream ports (`0x00210000`, `0x00220000`, `0x00230000`).
- **SD / microSD reader (`Genesys Logic 05E3:0749`):** Identified behind `Terminus FE1.1s` Port 3 (`0x00143000`) at `480 Mb/s`, dynamic card-detect enumeration, strictly single-LUN (both SD `4.1 GB` and microSD `7.9 GB` verified alone and in both simultaneous insertion orders).
- **Concurrent benchmark (`F_NOCACHE` USB 3.2 read/write + 4-stream HTTPS on `en5` + Dell `3840×2160 @ 60 Hz HBR3 × 2` + Baseus 100 W `82 W`):**
  - Isolated USB write (`512 MiB`, `F_NOCACHE`): **`71.35 MB/s`**; isolated read: **`153.19 MB/s`**; isolated Ethernet (`en5`): **`846.48 Mbps`** RX (`792.96 Mbps` HTTP, `0` errors).
  - **Concurrent (`1.5 GiB` USB read + 4-stream HTTPS Ethernet + 4K60 HDMI):** **`157.24 MB/s` USB + `515.99 Mbps` Ethernet = `~1.774 Gbps`**, `10/10` DP `HBR3 × 2` samples OK, `0` RX/TX errors, `SystemPowerIn = 39.41 W`.
- **Real Sleep / Wake (`pmset -g log`):** `Entering Sleep state` → `Wake from Deep Idle [CDNVA]` restored `6/6` USB devices, Dell 4K60, `en5` `1000baseT` + `ping 1.1.1.1` OK, mounted USB drive, and gained **`+113 mAh`** (`80% → 83%`).

### C. Samsung 4K@60Hz HDR10 (`SAM7226`) & macOS 26 Apple Silicon HDMI Audio Limitation

- **Video (`PASS`):** `SAM7222 → SAM7226` at `3840 × 2160 @ 60.00 Hz` (`HBR3 × 2`), macOS HDR enabled (`NSScreen maxPotentialEDR: 1 → 10`) with visually normal colors on TV and Mac.
- **HDMI Audio on macOS 26 (`FAIL — OS/Driver Caveat`):** CoreAudio enumerated `SAMSUNG` (`coreaudio_device_type_hdmi`), but playback failed after `10 s` with `Error: AudioQueueStart failed ('stop')` (`HALS_IOContext_Legacy_Impl::StartIOThread Error: 1937010544`), `DCPAVAudioDriver` `clock domain = 1835100526` (`'mcln'`), and stale `device UID` prefix `4C2D2272` (`SAM7222`). Failed across all 6 tested combinations (`6ch/48kHz/24-bit`, `6ch/44.1kHz/24-bit`, `2ch/44.1kHz/20-bit`, post-`killall coreaudiod`, `2ch/48kHz/16-bit @ 60 Hz` and `@ 30 Hz`, plus HDR off and bus-powered stock `Sink` `0x2109:0x0103`), matching the Apple Silicon `DCPAVAudioDriver` signature in [Apple Developer Forums thread 845929](https://developer.apple.com/forums/thread/845929) (`FB25041393`). Note that the exact same hub, HDMI cable, and Samsung TV output working HDMI audio on Windows 11 and Switch 2.
