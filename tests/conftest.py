"""Pytest fixtures providing 100% synthetic in-memory 8051 / SPI test images.

No proprietary vendor firmware binaries exist anywhere in this repository.
"""
from __future__ import annotations

import pytest

from oh102_re.constants import (
    SPI_FLASH_SIZE,
    VL103_FW1_END,
    VL103_FW1_START,
    VL103_IMAGE_SIZE,
)
from oh102_re.crc import patch_vl103_crc
from oh102_re.patcher import BASE_HOOKS, POWER_15V_HOOKS


def make_synthetic_vl103_rom() -> bytes:
    """Create a deterministic, 100% synthetic 32 KiB 8051 ROM with realistic stubs at hook sites."""
    rom = bytearray(b"\xff" * VL103_IMAGE_SIZE)

    # Zero-fill code region 0x0000..0x6FFF with NOPs so unreferenced bytes are harmless,
    # keeping code cave 0x7000..0x7FFD completely erased (0xFF).
    rom[0x0000:0x7000] = b"\x00" * 0x7000

    # Place exact stock hook bytes at each hook site
    for hook in BASE_HOOKS + POWER_15V_HOOKS:
        rom[hook.offset : hook.offset + len(hook.expected_old)] = hook.expected_old

    # Place RET (0x22) at stock continuation/callee targets so Sim8051 returns cleanly:
    # 0x586B: continuation after reset_veneer (0x5867..0x586A)
    rom[0x586B] = 0x22
    # 0x1599: boot_veneer target
    rom[0x1599] = 0x22
    # 0x191A: continuation after drp_source_first (0x18FB)
    rom[0x191A] = 0x22
    # 0x342B: stock DP Status Update builder (records call in XDATA[0x2BF0] = 0x5A, then RET)
    rom[0x342B : 0x342B + 7] = bytes([0x90, 0x2B, 0xF0, 0x74, 0x5A, 0xF0, 0x22])
    # 0x0F49: instruction immediately after LCALL 0x342B at 0x0F46 -> RET
    rom[0x0F49] = 0x22
    # 0x13C7: instruction immediately after 0x13C3..0x13C6 -> RET
    rom[0x13C7] = 0x22
    # 0x2887: stock 16-bit reserve divider stub -> copies IRAM 0x13->XDATA[0x2BF1], 0x14->XDATA[0x2BF2], RET
    rom[0x2887 : 0x2887 + 12] = bytes([
        0x90, 0x2B, 0xF1,  # MOV DPTR, #0x2BF1
        0xE5, 0x13,        # MOV A, 0x13
        0xF0,              # MOVX @DPTR, A
        0xA3,              # INC DPTR
        0xE5, 0x14,        # MOV A, 0x14
        0xF0,              # MOVX @DPTR, A
        0x22,              # RET
        0x00,
    ])
    # 0x2FCF and 0x2FD6: RET after LCALL 0x2887 at 0x2FCC / 0x2FD3
    rom[0x2FCF] = 0x22
    rom[0x2FD6] = 0x22

    patch_vl103_crc(rom)
    return bytes(rom)


def make_synthetic_spi_512k(fw1: bytes | None = None, fw2: bytes | None = None) -> bytes:
    """Create a synthetic 512 KiB SPI dump mimicking Baseus BS-OH102 flash geometry."""
    spi = bytearray(b"\xff" * SPI_FLASH_SIZE)
    # Synthetic non-FF placeholder in VL822 region (0x00000..0x1FFFF)
    spi[0x00000:0x00010] = b"SYNTH_VL822_HDR!"
    spi[0x02000:0x02010] = b"SYNTH_VL822_CODE"
    vl103_fw1 = fw1 if fw1 is not None else make_synthetic_vl103_rom()
    spi[VL103_FW1_START:VL103_FW1_END] = vl103_fw1
    if fw2 is not None:
        spi[0x28000:0x30000] = fw2
    return bytes(spi)


@pytest.fixture
def synthetic_vl103_rom() -> bytes:
    return make_synthetic_vl103_rom()


@pytest.fixture
def synthetic_spi_512k(synthetic_vl103_rom: bytes) -> bytes:
    return make_synthetic_spi_512k(fw1=synthetic_vl103_rom)
