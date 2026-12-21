# 04 — VIA Labs `VL103` (`138.81.2.38`) 8051 Firmware Analysis

This monograph documents the key USB-C PD 3.0 and DisplayPort Alt Mode state-machine mechanisms identified through static analysis and deterministic MCS-51 (`Sim8051`) simulation of the Baseus BS-OH102 `VL103` firmware (`138.81.2.38`).

> **IP Notice:** Only structural register maps, behavioral summaries, and our original code-cave assembly modules are presented here. No proprietary vendor binary bytes or full ROM disassemblies are published.

---

## 1. Key IRAM / Bit / XDATA Registers Identified

| Space | Address | Observed Semantic Role in `138.81.2.38` |
|---|---|---|
| Bit | `0x03` | Negotiated USB-PD specification revision (`1` = PD 3.0, `0` = PD 2.0) |
| Bit | `0x1B` | Pending `DP Attention` TX flag (feeds `XDATA[0x2BEB] = 0xAF` when allowed) |
| Bit | `0x21` | DisplayPort HPD High status flag |
| Bit | `0x25` | `DP Attention` debounce gate (`1` = ready to emit Attention; cleared during ~100 ms debounce) |
| Bit | `0x38` | DisplayPort Alt Mode active flag (set upon `DP Configure`) |
| Bit | `0x3A` | Port A DRP initialization latch (`0x18FB`) |
| Bit | `0x40` | SOP / SOP' packet routing bit for PD TX |
| IRAM | `0x13–0x14` | 16-bit hub power reserve argument (in `0.1 W` units) passed to `0x2887` |
| IRAM | `0x2F–0x30` | Active Port B (PD-IN) power contract indicator (`0x2F | 0x30 != 0` when negotiated) |
| IRAM | `0x36` | Active Port A role flags (`bit 0` = Power Role `1=Source/0=Sink`, `bit 1` = Data Role `1=DFP/0=UFP`) |
| IRAM | `0x41, 0x44, 0x45, 0x46` | Port A Type-C state machine: `0x44` = DRP preference (`0x04` Sink-first, `0x05` Source-first), `0x45` = target unattached state (`0x03` `Unattached.SNK`, `0x06` `Unattached.SRC`), `0x46` = current CC attach state |
| IRAM | `0x67` | Current PDO index (`0..6`) during Source Capabilities budget calculation |
| IRAM | `0x75` | Port B (PD-IN) attach state (`0x05` = external power adapter attached) |
| XDATA | `0x0070` | **`bit 7` (`0x80`): `300 ms` post-`DP Configure` HPD-enable gate** |
| XDATA | `0x1020–0x103E` | Hardware USB-PD TX FIFO (`0x103E.0` = TX trigger strobe) |
| XDATA | `0x2868+7*i` | Parsed Source PDO table (`+0` type, `+3..+4` voltage in 50 mV, `+5..+6` current in 10 mA) |
| XDATA | `0x28D1` | PD TX controller ready flag (`bit 0 == 1` when idle) |
| XDATA | `0x2944` | `DP_STATE` byte (`bit 7` = HPD High; `0x1A` = DP connected + HPD Low, `0x9A` = DP connected + HPD High) |
| XDATA | `0x2945` | `DP_STATE2` (`bit 0` = `IRQ_HPD`) |
| XDATA | `0x2949–0x294A` | `HPD_PREV` / `HPD_CODE` (`1` = Low, `2` = High) |
| XDATA | `0x2BEB` | Queued PD command byte (`0x00` = idle, `0xAF` = `DP Attention`) |
| XDATA | `0x2BE2` | *Unused in stock ROM* — used by `pd-dp-fixes` as `HPD_REARM_PEND` |

---

## 2. Three Behavioral Root Causes Discovered in Stock `138.81.2.38`

### Finding 1 — Sink-First DRP Attach Race (`0x18FB–0x1917`)

Even when an external USB-C PD charger is already plugged into Port B and has negotiated a valid contract (`@0x75 == 0x05` and `0x2F | 0x30 != 0`), stock `0x18FB` initializes upstream Port A as Sink-first DRP (`0x44 = 0x04`, `0x45 = 0x03`, `Unattached.SNK`).

- **Impact:** Strict Dual-Role USB-C hosts can race into a Sink-first attach or trigger unnecessary `PR_Swap` cycles on attach.
- **Patch (`drp_source_first` @ `0x7100`, hook `0x18FB`):** Switches Port A to Source-preferred DRP (`0x44 = 0x05`, `0x45 = 0x06`, `Unattached.SRC`) strictly when Port A is unattached (`0x46 ∈ {0x03, 0x06}`) AND Port B has an active PD contract. Immediately reverts to stock Sink-first (`0x44 = 0x04`, `0x45 = 0x03`) when external power is removed or not yet negotiated.

### Finding 2 — Silent `DP Attention` Drop During the First `300 ms` (`0x1451–0x1457`, `XDATA[0x0070].7`)

Tracing DisplayPort Hot-Plug Detect (`HPD`) across disconnect and re-attach exposed a subtle three-routine interaction:

1. On USB-C disconnect, routine `0x3453` clears `XDATA[0x0070].7 = 0`.
2. On `DP Configure`, routine `0x0F5A` activates DP Alt Mode (`bit 0x38 = 1`) and arms a **`300 ms` timer** (`@0x98 = 0x012C`). Only after `300 ms` elapses does `0x19AB` set `XDATA[0x0070].7 = 1`.
3. Meanwhile, the `DP Attention` dispatcher at `0x1451–0x1457` tests `XDATA[0x0070].7`. **If `XDATA[0x0070].7 == 0`, it executes `CLR 0x1B` and silently discards any pending `DP Attention`!**

- **Impact:** Any `DP Attention (HPD High)` queued within `300 ms` of `DP Configure` disappears without ever transmitting on CC, leaving strict DP hosts with a blank screen until HPD toggles again.
- **Patch (`dp_hpd_gate_guard` @ `0x7200`, hook `0x13C3`):** Holds `HPD_REARM_PEND` (`XDATA[0x2BE2]`) across `Src_Ready` polls until **all five preconditions** hold: `bit 0x38 == 1`, `bit 0x25 == 1`, `bit 0x1B == 0`, `XDATA[0x0070].7 == 1`, and `XDATA[0x2BEB] == 0`, guaranteeing `DP Attention (0x9A)` passes `0x1451–0x1457` intact.

### Finding 3 — Stale HPD High in `DP Status Update` (`0x0F46`)

On rapid hot-replugs while the hub remains externally powered (`Source + PD3`), `XDATA[0x2944]` can retain `bit 7 = 1` (HPD High) when `DP Status Update` (`0x0F46 -> 0x342B`) responds to the re-attaching host.

- **Impact:** Hosts that expect a clean `HPD Low (0x1A) -> DP Configure -> HPD High (0x9A)` transition may miss link training when `DP Status Update` already reports HPD High.
- **Patch (`dp_status_clean_hpd` @ `0x7180`, hook `0x0F46`):** In `Source + PD3`, **only when `XDATA[0x2944].7 == 1`** (so a hub with no HDMI cable attached never fabricates a phantom monitor!), clears `DP_STATE` to `0x1A` (HPD Low), clears stale `bit 0x1B`, and sets `XDATA[0x2BE2] = 1` so `dp_hpd_gate_guard` emits a clean `0x9A` rising edge once `XDATA[0x0070].7 == 1`. In bus-powered Sink mode or PD 2.0, passes straight through to stock `0x342B`.

---

## 3. Optional 15 V Hub Power Reserve Profile (`pd-dp-fixes-15v5w`)

Stock `138.81.2.38` reserves `8 W / 11 W / 18 W` for hub internal consumption depending on input PDO voltage/power tier. For a `15.0 V / 3.00 A` (45 W) adapter, subtracting `18 W` limits upstream 15 V current to `1.80 A` (27 W).

The optional `pd-dp-fixes-15v5w` profile hooks the 16-bit reserve division calls (`0x2FCC` and `0x2FD3` → `0x7280`) strictly for **Fixed `15.0 V` (`0x012C`) PDOs with source current `>= 2.60 A` (`0x0104`)**:
- `current >= 2.94 A` → sets reserve to `5.0 W` (`0x0032` in `0.1 W` units), advertising `15.0 V / 2.67 A` (~40 W).
- `2.60 A <= current <= 2.93 A` → scales reserve linearly so upstream current stays `>= 2.60 A`.
- All `5 V`, `9 V`, `20 V`, `< 2.60 A` `15 V`, and `PPS/APDO` PDOs remain **100% stock**.
