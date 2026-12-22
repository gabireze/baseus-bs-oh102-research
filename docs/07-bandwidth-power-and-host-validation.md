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
