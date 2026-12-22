# 07 — Concurrent Bandwidth, S3 Suspend/Resume & USB-PD Power Surplus Characterization

This monograph documents host measurements of the **Baseus BS-OH102 (StarJoy 8-in-1)** operating under simultaneous **4K@60Hz DisplayPort Alt Mode (Pin Assignment D)**, **USB 3.2 SuperSpeed mass storage**, **ASIX `AX88179A` Gigabit Ethernet**, **Windows 11 S3 Suspend/Resume**, and a **100 W source connected to PD-IN** on a high-draw laptop (`Lenovo Legion 5 15IAH7H`, Windows 11 Pro `10.0.26300`, NVIDIA RTX 3060 Laptop GPU).

> **Scope.** One unit, last documented firmware state, no new SPI readback or CC trace. Windows storage tests used reads. The Mac benchmark wrote and removed a temporary file and generated HTTPS traffic.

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

## 4. Interpreting OS Battery `ChargeRate` Under USB-PD Pass-Through (Battery observations)

A common pitfall when benchmarking USB-C hubs on high-wattage laptops is mistaking Windows `BatteryStatus.ChargeRate` for the total USB-PD power delivered by the hub. On a gaming laptop (`Lenovo Legion 5 15IAH7H`, normally shipped with a `300 W` DC adapter), an active `100 W` USB-C PD source powers the motherboard first and only routes the **residual surplus** into the battery.

The same Baseus 100 W charger supplied the direct and hub paths. Each active comparison used 15 battery samples over 30 seconds.

| Configuration | Thermal / Power State | `PowerOnline` / `Charging` | OS Battery `ChargeRate` (Mean / Range) | Observed Capacity Delta |
|---|---|---|---|---|
| **Unplugged baseline** | Performance (`SmartFanMode = 3`) | `False` / `False` | Discharging **`-62.71 W`** | Discharging |
| **Direct to laptop USB-C (no hub)** | Performance (`SmartFanMode = 3`) | `15/15` / `15/15` | **`+1.20 W`** (`0–1.92 W`) | `0 mWh` (30 s) |
| **Via Baseus BS-OH102 PD-IN** | Performance (`SmartFanMode = 3`) | `15/15` / `15/15` | **`+0.37 W`** (`0–1.79 W`) | `0 mWh` (30 s) |
| **Via Baseus BS-OH102 PD-IN** | Quiet (`Fn+Q` blue LED) | `15/15` / `15/15` | **`+1.24 W`** (`1.23–1.33 W`, steady) | `0 mWh` (30 s) |
| **Via hub + Samsung 4K60 HDR TV** | Quiet (internal panel off) | `True` / `True` | **`+2.40 W` to `+3.03 W`** | Charging |
| **Via hub across S3 snapshots (~70 s)** | S3 Sleep | `True` / `True` | Substantial sleep charge surplus | **`+560 mWh` (`68% → 69%`)** |

**Measured on Windows 11.** The Legion 5 battery averaged 1.20 W direct and 0.37 W via the hub in performance mode. Quiet mode via the hub averaged 1.24 W. The 560 mWh gain spans the snapshots around S3, including transitions. Different modes and system loads prevent an equivalence or throttling verdict. A controlled comparison needs matched state of charge, load and temperature plus a power trace.

## 5. MacBook Air M3 and cross-host evidence

The following results apply to one BS-OH102 with `V7-SF-HPD2` (CRC `0x2076`). The Mac ran macOS 26.6.2. Direct connections bypassed the hub. [Published captures](../evidence/README.md) contain host observations. Each row lists what was checked, the outcome and the remaining limit.

### USB-PD profiles reported by the Mac

[AppleSmartBattery menus](../evidence/macos_01_usb_pd_pdo_ab_matrix.json) list maximum current in **mA** at each voltage. A dash means the profile was absent. The host selected 20 V in all seven snapshots.

| ID | Supply and connection | 5 V | 9 V | 12 V | 15 V | 20 V | Available at 20 V |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P1 | Baseus 100 W direct | 3000 | 3000 | 3000 | 3000 | 5000 | 100 W |
| P2 | Baseus added after hub attachment | 100 | 1000 | 1500 | 2670 | 4100 | 82 W |
| P3 | Baseus powering hub before replug | 100 | 1000 | 1500 | 2670 | 4100 | 82 W |
| P4 | Dell 65 W direct | 3000 | 3000 | — | 3000 | 3250 | 65 W |
| P5 | Dell via hub, settled | 800 | 1780 | — | 2670 | 2700 | 54 W |
| P6 | Nintendo 60 W direct | 3000 | 3000 | — | 3000 | 3000 | 60 W |
| P7 | Nintendo via hub | 800 | 1780 | — | 2670 | 2450 | 49 W |

**Measured.** P2 and P3 show 82 W available, with system input of 41.083 W and 40.776 W respectively and charging active. P7 shows 49 W available with charging inactive at that instant. Battery charge rate, system input and profile maximum are separate quantities.

**Derived.** At 15 V the change from 3.00 to 2.67 A corresponds to 45.00 → 40.05 W, consistent with a nominal 5 W reserve. The 20 V differences of 18, 11 and 11 W describe available power. Actual hub dissipation and the console's selected contract remain unknown.

**Hypothesis.** The higher-rated supply yielded lower limits at 5 and 9 V. A source-dependent reserve policy could explain this. Testing other supplies with matching menus would help isolate the cause.

### Evidence matrix and limits

| Host and condition | Check | Outcome and evidence | Confidence and follow-up |
| --- | --- | --- | --- |
| M3, no PD-IN, with and without HDMI | SOP and display detection | [VIA 2109:0103](../evidence/macos_01_usb_pd_pdo_ab_matrix.json), DP active only with HDMI | Observed in host snapshots |
| M3, Baseus before attach | 4K60 under dock identity | [057E:2062 and active DP](../evidence/macos_01_usb_pd_pdo_ab_matrix.json) | Observed. The public P2 power record lacks a paired SOP field. Repeat both orders to compare identities |
| M3, Nintendo PD-IN without HDMI | Phantom display | [2109:0103, DP inactive](../evidence/macos_01_usb_pd_pdo_ab_matrix.json) | Observed. Presence of PD-IN alone does not predict identity |
| M3, individual USB-A ports and alternating cards | Link speed and card selection | [Three 5 Gb/s links, Genesys 05E3:0749 at 480 Mb/s](../evidence/macos_02_usb_topology_and_sd_reader.json) | Observed. The first card remained available in both orders tested |
| M3, Baseus 100 W and Dell 4K60 | Concurrent I/O | [157.24 MB/s USB, 515.99 Mbps interface RX, 478.33 Mbps HTTP](../evidence/macos_03_benchmark_concurrent_4k60_usb_ethernet.json) | Observed. Internet variance leaves contention unresolved |
| M3, same load across sleep | Device recovery | [Six USB nodes before and after, 2995 → 3108 mAh](../evidence/macos_04_sleep_wake.json) | Observed over 197 s including transitions. Counts alone cannot establish identical devices |
| M3, Samsung with Baseus 100 W | Active HDR10 | [4K60, SAM7222 → SAM7226, EDR current 1, potential 10](../evidence/macos_05_samsung_hdr10_and_dcpav_audio.json) | Inconclusive. Colors looked normal. Confirm the input signal at the TV during HDR playback |
| M3, Samsung, power order per trial unavailable | HDMI playback | [Six failures, error 1937010544](../evidence/macos_05_samsung_hdr10_and_dcpav_audio.json) | Observed failure. Cause unresolved |
| Legion 5, Windows 11, Baseus 100 W | Battery and resume | [Direct and hub samples](../evidence/README.md), [S3 events](../evidence/s3_suspend_03_power_events.json) | Charging observed. No on-wire PD measurement |
| Legion 5, Samsung after HDMI replug | HDR and audio | [10-bit HDR enabled](../evidence/samsung_tv_02_hdr10_edid_7226.json) and audible playback reported | Observed after replug. First connection was SDR |

### Interpretation and next controls

- **Windows.** The [combined run](../evidence/benchmark_concurrent_4k60_usb_ethernet.json) recorded 149.54 MB/s storage reads and 794.76 Mbps network traffic with 4K60. Repeat the battery comparison separately from the throughput benchmark.

- **Throughput.** The benchmark wrote and removed a 512 MiB temporary file. Isolated write/read rates were 71.35/153.19 MB/s. Interface RX fell from 846.48 to 515.99 Mbps with concurrent reads. The approximate 1.774 Gbps combines averages over overlapping 10.243 s USB and 10.035 s network windows. The report summarizes ten good HBR3 × 2 samples and zero interface errors. Repeat five times per condition against a local server with the same display mode.
- **Resume.** The battery gained 113 mAh between snapshots. Repeat ten cycles and compare device identity, ports, link speeds, mounts, display and network after each wake.
- **Audio.** CoreAudio enumerated Samsung, but all six playback attempts failed at `AudioQueueStart` (including stereo at 48 kHz at both 60 and 30 Hz). Working audio on Windows and Switch 2 narrows the investigation. A driver, TV, converter or firmware interaction remains possible. Compare another adapter with the same Mac, TV and cable, then another TV with this hub. Record audible output, format, power order and SOP together. The forum reference is context only.
- **Identity.** A host snapshot cannot distinguish cached values from fresh negotiation. Capture CC traffic before attributing timing or message order to firmware.

Run `python -m pytest -q tests/test_host_evidence.py` to check the published profiles, rates, sleep interval and diagnostics offline.
