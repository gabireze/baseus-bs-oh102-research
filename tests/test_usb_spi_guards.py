"""Unit tests proving every hard safety lock in the guarded WinUSB SPI layer."""
from __future__ import annotations

import hashlib
import pytest

from oh102_re import usb_spi
from oh102_re.constants import (
    EXPECTED_JEDEC_P25Q40H,
    SPI_FLASH_SIZE,
    SPI_SECTOR_SIZE,
    VL103_FW1_END,
    VL103_FW1_START,
    VL103_FW2_END,
    VL103_FW2_START,
    VL822_REGION_END,
)
from oh102_re.crc import patch_vl103_crc
from oh102_re.usb_spi import (
    SafetyViolationError,
    assert_erase_address_allowed,
    assert_program_address_allowed,
    flash_vl103_guarded,
    read_and_verify_double_dump,
)


class FakeSpiFlash:
    """In-memory NOR flash mock enforcing identical address guards as GuardedWinUsbSpi."""

    def __init__(
        self,
        initial: bytes,
        *,
        jedec: bytes = EXPECTED_JEDEC_P25Q40H + b"\x85",
        sr1: int = 0x00,
        sr2: int = 0x00,
        fail_program_at: int | None = None,
        flip_on_second_read: bool = False,
    ):
        assert len(initial) == SPI_FLASH_SIZE
        self.mem = bytearray(initial)
        self.jedec = jedec
        self.sr1 = sr1
        self.sr2 = sr2
        self.fail_program_at = fail_program_at
        self.flip_on_second_read = flip_on_second_read
        self._full_reads = 0
        self.ops: list[tuple[str, int]] = []

    def read_jedec(self) -> bytes:
        return self.jedec

    def read_sr1(self) -> int:
        return self.sr1

    def read_sr2(self) -> int:
        return self.sr2

    def read_range(self, start: int, length: int) -> bytes:
        data = bytearray(self.mem[start : start + length])
        if start == 0 and length == SPI_FLASH_SIZE:
            self._full_reads += 1
            if self.flip_on_second_read and self._full_reads == 2:
                data[0x1234] ^= 0x01
        return bytes(data)

    def erase_4k_guarded(self, addr: int) -> tuple[int, float]:
        assert_erase_address_allowed(addr)
        self.ops.append(("erase", addr))
        self.mem[addr : addr + SPI_SECTOR_SIZE] = b"\xff" * SPI_SECTOR_SIZE
        return 1, 15.0

    def program_64_guarded(self, addr: int, data: bytes) -> tuple[int, float]:
        assert_program_address_allowed(addr, len(data))
        if self.fail_program_at == addr:
            self.fail_program_at = None  # fail once, allow rollback
            raise RuntimeError("Simulated USB transfer drop during Page Program")
        self.ops.append(("program", addr))
        # NOR flash semantics: programming can only clear 1 -> 0 bits
        for i, b in enumerate(data):
            self.mem[addr + i] &= b
        return 1, 2.5


@pytest.mark.parametrize("bad_addr", [0x00000, 0x02000, 0x1F000, 0x20040, 0x30000, 0x7F000])
def test_hard_erase_address_lock_blocks_vl822_and_tail(bad_addr: int):
    with pytest.raises(SafetyViolationError, match="HARD SAFETY LOCK"):
        assert_erase_address_allowed(bad_addr)


@pytest.mark.parametrize("bad_addr", [0x00000, 0x1FFC0, 0x20001, 0x30000, 0x7FFC0])
def test_hard_program_address_lock_blocks_vl822_and_tail(bad_addr: int):
    with pytest.raises(SafetyViolationError, match="HARD SAFETY LOCK"):
        assert_program_address_allowed(bad_addr, 64)


def test_double_read_dump_verifies_and_detects_corruption(synthetic_spi_512k: bytes):
    spi_ok = FakeSpiFlash(synthetic_spi_512k)
    data, rep = read_and_verify_double_dump(spi_ok)
    assert data == synthetic_spi_512k
    assert rep["double_read_verified"] is True

    spi_bad = FakeSpiFlash(synthetic_spi_512k, flip_on_second_read=True)
    with pytest.raises(SafetyViolationError, match="Double-read verification FAILED"):
        read_and_verify_double_dump(spi_bad)


def test_guarded_flash_workflow_mirrors_fw2_first_and_never_touches_vl822(
    monkeypatch, synthetic_spi_512k: bytes, synthetic_vl103_rom: bytes
):
    # Temporarily bind expected stock hash/CRC to the synthetic ROM for isolated guard testing
    synth_sha = hashlib.sha256(synthetic_vl103_rom).hexdigest()
    synth_crc = int.from_bytes(synthetic_vl103_rom[-2:], "little")
    monkeypatch.setattr(usb_spi, "STOCK_VL103_SHA256", synth_sha)
    monkeypatch.setattr(usb_spi, "STOCK_VL103_CRC16_USB", synth_crc)

    target = bytearray(synthetic_vl103_rom)
    target[0x7000:0x7004] = b"\x02\x15\x99\x00"
    patch_vl103_crc(target)
    target_bytes = bytes(target)

    spi = FakeSpiFlash(synthetic_spi_512k)

    # Must refuse without explicit brick-risk acknowledgment
    with pytest.raises(SafetyViolationError, match="--i-understand-brick-risk"):
        flash_vl103_guarded(spi, synthetic_spi_512k, target_bytes, acknowledge_brick_risk=False)

    # Must refuse if SR1 != 0x00
    spi_protected = FakeSpiFlash(synthetic_spi_512k, sr1=0x1C)
    with pytest.raises(SafetyViolationError, match="Unexpected SPI status"):
        flash_vl103_guarded(spi_protected, synthetic_spi_512k, target_bytes, acknowledge_brick_risk=True)

    # Full guarded flash succeeds: FW2 mirrored FIRST, then FW1 flashed, VL822 & tail untouched
    report = flash_vl103_guarded(spi, synthetic_spi_512k, target_bytes, acknowledge_brick_risk=True)
    assert report["stage4_full_512k_audit"]["ALL_CHECKS_PASSED"] is True
    assert spi.mem[:VL822_REGION_END] == synthetic_spi_512k[:VL822_REGION_END]
    assert spi.mem[VL103_FW1_START:VL103_FW1_END] == target_bytes
    assert spi.mem[VL103_FW2_START:VL103_FW2_END] == synthetic_vl103_rom
    assert spi.mem[VL103_FW2_END:] == b"\xff" * (SPI_FLASH_SIZE - VL103_FW2_END)

    # Confirm first write op targeted FW2 (0x28000) before FW1 (0x20000)
    first_erase_addrs = [addr for op, addr in spi.ops if op == "erase"]
    assert first_erase_addrs[0] == VL103_FW2_START
    assert VL103_FW1_START in first_erase_addrs[8:]

    # Factory restore with --clear-fw2 returns exact original 512 KiB backup!
    restore_report = flash_vl103_guarded(
        spi,
        synthetic_spi_512k,
        synthetic_vl103_rom,
        acknowledge_brick_risk=True,
        is_stock_restore=True,
        clear_fw2_on_stock=True,
    )
    assert restore_report["stage4_full_512k_audit"]["ALL_CHECKS_PASSED"] is True
    assert bytes(spi.mem) == synthetic_spi_512k


def test_guarded_flash_auto_rolls_back_fw1_on_write_error(
    monkeypatch, synthetic_spi_512k: bytes, synthetic_vl103_rom: bytes
):
    synth_sha = hashlib.sha256(synthetic_vl103_rom).hexdigest()
    synth_crc = int.from_bytes(synthetic_vl103_rom[-2:], "little")
    monkeypatch.setattr(usb_spi, "STOCK_VL103_SHA256", synth_sha)
    monkeypatch.setattr(usb_spi, "STOCK_VL103_CRC16_USB", synth_crc)

    target = bytearray(synthetic_vl103_rom)
    target[0x7000] = 0x22
    patch_vl103_crc(target)

    # Inject write failure inside FW1 (0x20000)
    spi = FakeSpiFlash(synthetic_spi_512k, fail_program_at=0x20000)
    with pytest.raises(RuntimeError, match="Simulated USB transfer drop"):
        flash_vl103_guarded(spi, synthetic_spi_512k, bytes(target), acknowledge_brick_risk=True)

    # Auto-rollback must have restored BOTH FW1 and FW2 to verified stock!
    assert spi.mem[VL103_FW1_START:VL103_FW1_END] == synthetic_vl103_rom
    assert spi.mem[VL103_FW2_START:VL103_FW2_END] == synthetic_vl103_rom
