# VL103 `138.81.2.38` 8051 Assembly Modules

This directory contains **100% original MCS-51 (8051) assembly** written for educational analysis, simulation, and reproducible patch generation against a user-supplied stock `VL103` (`138.81.2.38`) dump from a **Baseus BS-OH102 (StarJoy 8-in-1)** hub.

No proprietary vendor firmware binaries are included in this repository.

## Profiles

| Profile | Source File | Code-Cave Region | Expected Output (`CRC-16/USB` / `SHA-256`) | Summary |
|---|---|---|---|---|
| `pd-dp-fixes` | [`pd_dp_fixes.asm`](pd_dp_fixes.asm) | `0x7000–0x7240` (220 B) | `0x0AF3` / `9263bbd2...86cdc8b` | Source-preferred DRP attach policy (`0x18FB`), clean `DP Status Update` initial HPD state (`0x0F46`), and `300 ms` HPD-gate safe `DP Attention` pump (`0x13C3` + boot/reset state clear veneers at `0x5867` / `0x5ABA`). |
| `pd-dp-fixes-15v5w` | [`pd_dp_fixes_15v5w.asm`](pd_dp_fixes_15v5w.asm) | `0x7000–0x72EF` (332 B) | `0x4D49` / `a5814f6f...e69a304b` | Everything in `pd-dp-fixes` plus a configurable 5.0 W hub power reserve for `15.0 V >= 2.60 A` Fixed PDOs (`0x2FCC` / `0x2FD3`), leaving 5 V, 9 V, 20 V, `< 2.60 A` 15 V, and PPS/APDO PDOs stock. |
| `identity-check` | *(none)* | *(read-only)* | `0x6111` / `fedf2a43...5e8fd56` | Verifies stock `SHA-256`, `CRC-16/USB`, erased code cave, and every hook site byte-guard without mutating any bytes. |

## Hook Table

| Offset | Expected Stock Bytes | Replacement Bytes | Purpose |
|---|---|---|---|
| `0x5867` | `E4 90 2A 28` | `02 70 00 00` | Common PD reset veneer (`XDATA[0x2BE2] = 0`) |
| `0x5ABA` | `02 15 99` | `02 70 10` | Post-boot init veneer (`XDATA[0x2BE2] = 0`) |
| `0x18FB` | `20 3A 1C` | `02 71 00` | Source-first Port A DRP policy when Port B PD power is active |
| `0x0F46` | `12 34 2B` | `12 71 80` | Clean initial HPD Low (`0x1A`) in `Source+PD3` `DP Status Update` |
| `0x13C3` | `90 2A 39 E0` | `02 72 00 00` | `Src_Ready` `300 ms` HPD-gate safe `DP Attention` pump |
| `0x2FCC` | `12 28 87` | `12 72 80` | *(Profile `pd-dp-fixes-15v5w` only)* 15 V 5.0 W reserve (quotient call) |
| `0x2FD3` | `12 28 87` | `12 72 80` | *(Profile `pd-dp-fixes-15v5w` only)* 15 V 5.0 W reserve (remainder call) |
