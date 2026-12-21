"""End-to-end tests for deterministic patching and 8051 simulation of all VL103 modules."""
from __future__ import annotations

import pytest

from oh102_re.crc import verify_vl103_crc
from oh102_re.patcher import build_profile
from oh102_re.sim8051 import Sim8051


def test_patcher_refuses_non_stock_image_without_synthetic_flag(synthetic_vl103_rom: bytes):
    with pytest.raises(ValueError, match="does not match Baseus BS-OH102 stock VL103"):
        build_profile(synthetic_vl103_rom, "pd-dp-fixes", allow_synthetic=False)


def test_patcher_deterministic_for_all_profiles(synthetic_vl103_rom: bytes):
    for profile_name in ("pd-dp-fixes", "pd-dp-fixes-15v5w", "identity-check"):
        img1, m1 = build_profile(synthetic_vl103_rom, profile_name, allow_synthetic=True)
        img2, m2 = build_profile(synthetic_vl103_rom, profile_name, allow_synthetic=True)
        assert img1 == img2
        assert m1["output_sha256"] == m2["output_sha256"]
        ok, stored, calc = verify_vl103_crc(img1)
        assert ok is True and stored == calc


def test_sim_drp_source_first_policy(synthetic_vl103_rom: bytes):
    patched, _ = build_profile(synthetic_vl103_rom, "pd-dp-fixes", allow_synthetic=True)

    # Case 1: Port A unattached (0x46=0x03) + Port B PD power active (@0x75=0x05, 0x2F=0x01)
    sim = Sim8051(patched)
    sim.iram[0x46] = 0x03
    sim.iram[0x75] = 0x05
    sim.iram[0x2F] = 0x01
    sim.iram[0x44] = 0x04
    sim.iram[0x45] = 0x03
    sim.call_func(0x18FB)
    assert sim.read_bit(0x3A) == 1
    assert sim.iram[0x44] == 0x05  # Source-preferred DRP
    assert sim.iram[0x45] == 0x06  # Unattached.SRC

    # Case 2: Already source-first (0x44=0x05) after detach left Port A in 0x46=0x03 -> push back to 0x06
    sim.iram[0x46] = 0x03
    sim.iram[0x45] = 0x03
    sim.call_func(0x18FB)
    assert sim.iram[0x45] == 0x06

    # Case 3: Charger present but contract not negotiated yet (0x2F=0, 0x30=0) -> revert to Sink-first
    sim.iram[0x2F] = 0x00
    sim.iram[0x30] = 0x00
    sim.call_func(0x18FB)
    assert sim.read_bit(0x3A) == 0
    assert sim.iram[0x44] == 0x04
    assert sim.iram[0x45] == 0x03

    # Case 4: Charger unplugged (@0x75=0x00) while 0x44=0x05 -> revert cleanly to stock Sink-first
    sim.iram[0x75] = 0x00
    sim.iram[0x44] = 0x05
    sim.iram[0x45] = 0x06
    sim.write_bit(0x3A, 1)
    sim.call_func(0x18FB)
    assert sim.read_bit(0x3A) == 0
    assert sim.iram[0x44] == 0x04
    assert sim.iram[0x45] == 0x03

    # Case 5: Port A already attached (0x46=0x05) -> untouched
    sim.iram[0x46] = 0x05
    sim.iram[0x75] = 0x05
    sim.iram[0x2F] = 0x01
    sim.iram[0x44] = 0x04
    sim.call_func(0x18FB)
    assert sim.iram[0x44] == 0x04


def test_sim_dp_status_clean_hpd_and_no_phantom_display(synthetic_vl103_rom: bytes):
    patched, _ = build_profile(synthetic_vl103_rom, "pd-dp-fixes", allow_synthetic=True)

    # Case A: Source + PD3 + stale HPD High (0x9A) -> clears to 0x1A, arms XDATA[0x2BE2]=1, calls 0x342B
    sim = Sim8051(patched)
    sim.iram[0x36] = 0x01  # Source
    sim.write_bit(0x03, 1)  # PD 3.0
    sim.write_bit(0x1B, 1)  # stale pending Attention
    sim.xdata[0x2944] = 0x9A
    sim.xdata[0x2945] = 0x01
    sim.call_func(0x0F46)
    assert sim.xdata[0x2944] == 0x1A
    assert sim.xdata[0x2945] == 0x00
    assert sim.xdata[0x294A] == 0x01
    assert sim.xdata[0x2949] == 0x01
    assert sim.read_bit(0x1B) == 0
    assert sim.xdata[0x2BE2] == 0x01
    assert sim.xdata[0x2BF0] == 0x5A  # stock 0x342B invoked

    # Case B: Source + PD3 + NO display attached (HPD Low 0x1A) -> must NOT arm XDATA[0x2BE2]
    sim2 = Sim8051(patched)
    sim2.iram[0x36] = 0x01
    sim2.write_bit(0x03, 1)
    sim2.xdata[0x2944] = 0x1A
    sim2.call_func(0x0F46)
    assert sim2.xdata[0x2944] == 0x1A
    assert sim2.xdata[0x2BE2] == 0x00
    assert sim2.xdata[0x2BF0] == 0x5A

    # Case C: Bus-powered Sink (no charger) -> 100% stock pass-through even with HPD High
    sim3 = Sim8051(patched)
    sim3.iram[0x36] = 0x00
    sim3.write_bit(0x03, 1)
    sim3.xdata[0x2944] = 0x9A
    sim3.call_func(0x0F46)
    assert sim3.xdata[0x2944] == 0x9A
    assert sim3.xdata[0x2BE2] == 0x00
    assert sim3.xdata[0x2BF0] == 0x5A


def test_sim_300ms_hpd_gate_guard_and_reset_veneers(synthetic_vl103_rom: bytes):
    patched, _ = build_profile(synthetic_vl103_rom, "pd-dp-fixes", allow_synthetic=True)
    sim = Sim8051(patched)
    sim.xdata[0x2BE2] = 0x01
    sim.xdata[0x2944] = 0x1A
    sim.xdata[0x2A39] = 0x01
    sim.write_bit(0x38, 1)  # DP active
    sim.write_bit(0x25, 1)  # Attention debounce ready
    sim.write_bit(0x1B, 0)
    sim.xdata[0x2BEB] = 0x00

    # While 300 ms HPD-enable gate is still closed (XDATA[0x0070].7 == 0), pump MUST hold!
    sim.xdata[0x0070] = 0x00
    sim.call_func(0x13C3)
    assert sim.xdata[0x2BE2] == 0x01
    assert sim.xdata[0x2944] == 0x1A
    assert sim.read_bit(0x1B) == 0
    assert sim.acc == 0x01  # replayed MOV DPTR,#0x2A39; MOVX A,@DPTR

    # Once t >= 300 ms (XDATA[0x0070].7 == 1), pump fires HPD High (0x9A) and sets bit 0x1B
    sim.xdata[0x0070] = 0x80
    sim.call_func(0x13C3)
    assert sim.xdata[0x2BE2] == 0x00
    assert sim.xdata[0x2944] == 0x9A
    assert sim.xdata[0x294A] == 0x02
    assert sim.xdata[0x2949] == 0x02
    assert sim.read_bit(0x21) == 1
    assert sim.read_bit(0x1B) == 1
    assert sim.acc == 0x01

    # Verify reset_veneer (0x5867) and boot_veneer (0x5ABA) clear XDATA[0x2BE2]
    sim.xdata[0x2BE2] = 0x01
    sim.call_func(0x5867)
    assert sim.xdata[0x2BE2] == 0x00
    assert sim.dptr == 0x2A28

    sim.xdata[0x2BE2] = 0x01
    sim.call_func(0x5ABA)
    assert sim.xdata[0x2BE2] == 0x00


def test_sim_15v_5w_power_reserve_profile(synthetic_vl103_rom: bytes):
    patched, _ = build_profile(synthetic_vl103_rom, "pd-dp-fixes-15v5w", allow_synthetic=True)

    def run_pdo(pdo_type: int, voltage_50mv: int, current_10ma: int, stock_reserve_01w: int = 180) -> int:
        sim = Sim8051(patched)
        sim.iram[0x67] = 2  # PDO index 2 -> 0x2868 + 14 = 0x2876
        base = 0x2868 + 2 * 7
        sim.xdata[base + 0] = (pdo_type & 0x03) << 6
        sim.xdata[base + 3] = (voltage_50mv >> 8) & 0xFF
        sim.xdata[base + 4] = voltage_50mv & 0xFF
        sim.xdata[base + 5] = (current_10ma >> 8) & 0xFF
        sim.xdata[base + 6] = current_10ma & 0xFF
        sim.iram[0x13] = (stock_reserve_01w >> 8) & 0xFF
        sim.iram[0x14] = stock_reserve_01w & 0xFF
        sim.call_func(0x2FCC)
        return (sim.xdata[0x2BF1] << 8) | sim.xdata[0x2BF2]

    # 15.0 V (300 * 50 mV) / 3.00 A (300 * 10 mA) -> 5.0 W reserve (50 * 0.1 W)
    assert run_pdo(0, 300, 300) == 50
    # 15.0 V / 2.60 A (260 * 10 mA) -> 0.0 W floor to keep >= 2.60 A
    assert run_pdo(0, 300, 260) == 0
    # 15.0 V / 2.80 A (280 * 10 mA) -> (280-260)*1.5 = 30 (3.0 W)
    assert run_pdo(0, 300, 280) == 30
    # 15.0 V / 2.00 A (< 2.60 A) -> stock reserve untouched (180)
    assert run_pdo(0, 300, 200) == 180
    # 20.0 V / 3.25 A -> stock reserve untouched (180)
    assert run_pdo(0, 400, 325) == 180
    # 5.0 V / 3.00 A -> stock reserve untouched (80)
    assert run_pdo(0, 100, 300, stock_reserve_01w=80) == 80
    # PPS / APDO (type=3) -> stock reserve untouched (180)
    assert run_pdo(3, 300, 300) == 180
