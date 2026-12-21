"""Unit tests for the deterministic two-pass MCS-51 (8051) assembler."""
from __future__ import annotations

import pytest

from oh102_re.asm8051 import assemble


def test_basic_instructions_and_labels():
    src = """
    .org 0x7000
    start:
        clr a
        mov dptr, #0x2be2
        movx @dptr, a
        cjne a, #0x01, done
        nop
    done:
        ljmp 0x1599
    """
    mem, labels = assemble(src)
    assert labels["start"] == 0x7000
    assert labels["done"] == 0x7009
    assert bytes(mem[a] for a in range(0x7000, 0x700C)) == bytes([
        0xE4,                   # clr a
        0x90, 0x2B, 0xE2,       # mov dptr, #0x2be2
        0xF0,                   # movx @dptr, a
        0xB4, 0x01, 0x01,       # cjne a, #0x01, +1
        0x00,                   # nop
        0x02, 0x15, 0x99,       # ljmp 0x1599
    ])


def test_mov_direct_to_direct_operand_order():
    # MCS-51 opcode 0x85 encodes `MOV dst, src` as `85 <src> <dst>`
    mem, _ = assemble(".org 0x7000\nmov 0x30, 0x20\n")
    assert [mem[0x7000], mem[0x7001], mem[0x7002]] == [0x85, 0x20, 0x30]


def test_enforces_allowed_code_cave_bounds():
    with pytest.raises(ValueError, match="outside allowed ranges"):
        assemble(".org 0x6FFF\nnop\n", allowed_ranges=((0x7000, 0x7FFE),))


def test_rejects_overlapping_origins():
    src = """
    .org 0x7000
        ljmp 0x1234
    .org 0x7001
        nop
    """
    with pytest.raises(ValueError, match="overlapping byte"):
        assemble(src)


def test_rejects_out_of_range_relative_branch():
    src = ".org 0x7000\nsjmp far_away\n.org 0x7200\nfar_away:\nret\n"
    with pytest.raises(ValueError, match="Relative branch out of range"):
        assemble(src)


def test_rejects_duplicate_labels():
    src = ".org 0x7000\ndup:\nnop\ndup:\nret\n"
    with pytest.raises(ValueError, match="duplicate label"):
        assemble(src)
