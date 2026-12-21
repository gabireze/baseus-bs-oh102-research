"""Unit tests for CRC-16/USB and the 512 KiB / 32 KiB SPI layout analyzer."""
from __future__ import annotations

import pytest

from oh102_re.crc import crc16_usb, patch_vl103_crc, verify_vl103_crc
from oh102_re.spi_analyzer import extract_vl103_slice, inspect_image

from conftest import make_synthetic_spi_512k, make_synthetic_vl103_rom


def test_crc16_usb_standard_check_vector():
    # Standard CRC-16/USB check value for ASCII "123456789" is 0xB4C8
    assert crc16_usb(b"123456789") == 0xB4C8


def test_verify_and_patch_vl103_crc_detects_single_bit_flip(synthetic_vl103_rom: bytes):
    ok, stored, calc = verify_vl103_crc(synthetic_vl103_rom)
    assert ok is True
    assert stored == calc

    corrupted = bytearray(synthetic_vl103_rom)
    corrupted[0x1234] ^= 0x01
    ok2, stored2, calc2 = verify_vl103_crc(bytes(corrupted))
    assert ok2 is False
    assert stored2 != calc2

    new_crc = patch_vl103_crc(corrupted)
    ok3, stored3, calc3 = verify_vl103_crc(bytes(corrupted))
    assert ok3 is True
    assert stored3 == calc3 == new_crc


def test_inspect_32k_image(synthetic_vl103_rom: bytes):
    report = inspect_image(synthetic_vl103_rom)
    assert report["image_type"] == "vl103_32k"
    assert report["size_bytes"] == 0x8000
    assert report["vl103"]["crc_valid"] is True
    assert report["vl103"]["cave_7000_7ffd_all_ff"] is True
    assert report["vl103"]["cave_used_bytes"] == 0
    assert report["vl103"]["matches_known_stock_138_81_2_38"] is False


def test_inspect_512k_single_and_dual_bank(synthetic_vl103_rom: bytes):
    single = make_synthetic_spi_512k(fw1=synthetic_vl103_rom, fw2=None)
    rep1 = inspect_image(single)
    assert rep1["image_type"] == "spi_flash_512k"
    assert rep1["dual_bank_status"] == "single_bank_fw1_only"
    assert rep1["vl103_fw1"]["crc_valid"] is True
    assert rep1["vl103_fw2"]["is_erased"] is True
    assert rep1["tail_region"]["all_ff"] is True

    mirrored = make_synthetic_spi_512k(fw1=synthetic_vl103_rom, fw2=synthetic_vl103_rom)
    rep2 = inspect_image(mirrored)
    assert rep2["dual_bank_status"] == "mirrored_identical"
    assert rep2["vl103_fw2"]["crc_valid"] is True

    alt_fw1 = bytearray(make_synthetic_vl103_rom())
    alt_fw1[0x7000] = 0x00
    patch_vl103_crc(alt_fw1)
    distinct = make_synthetic_spi_512k(fw1=bytes(alt_fw1), fw2=synthetic_vl103_rom)
    rep3 = inspect_image(distinct)
    assert rep3["dual_bank_status"] == "dual_bank_distinct"
    assert rep3["vl103_fw1"]["cave_used_bytes"] == 1


def test_extract_vl103_slice_and_invalid_size(synthetic_spi_512k: bytes, synthetic_vl103_rom: bytes):
    assert extract_vl103_slice(synthetic_spi_512k, bank="fw1") == synthetic_vl103_rom
    assert extract_vl103_slice(synthetic_spi_512k, bank="fw2") == b"\xff" * 0x8000
    assert extract_vl103_slice(synthetic_vl103_rom) == synthetic_vl103_rom

    with pytest.raises(ValueError, match="Unsupported image size"):
        inspect_image(b"\x00" * 1024)
