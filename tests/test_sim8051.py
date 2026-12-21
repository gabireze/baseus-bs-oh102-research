"""Unit tests for the deterministic MCS-51 CPU + VL103 TX FIFO simulator."""
from __future__ import annotations

from oh102_re.asm8051 import assemble
from oh102_re.sim8051 import Sim8051


def test_arithmetic_mul_div_and_xdata():
    src = """
    .org 0x7000
    entry:
        mov a, #20
        mov 0xf0, #3
        mul ab
        clr c
        rrc a
        mov dptr, #0x2be0
        movx @dptr, a
        ret
    """
    mem, _ = assemble(src)
    code = bytearray(0x8000)
    for addr, b in mem.items():
        code[addr] = b
    sim = Sim8051(bytes(code))
    sim.call_func(0x7000)
    assert sim.xdata[0x2BE0] == 30


def test_vl103_tx_fifo_capture():
    src = """
    .org 0x7000
    send_pkt:
        mov dptr, #0x1020
        mov a, #0x8f        ; VDM header lo (PD3, msg_type=0x0F)
        movx @dptr, a
        inc dptr
        mov a, #0x11        ; NDO=1, Source
        movx @dptr, a
        inc dptr
        mov a, #0x41        ; VDO0 = 0xFF018041 (LE)
        movx @dptr, a
        inc dptr
        mov a, #0x80
        movx @dptr, a
        inc dptr
        mov a, #0x01
        movx @dptr, a
        inc dptr
        mov a, #0xff
        movx @dptr, a
        mov dptr, #0x103e   ; TX trigger strobe
        mov a, #0x01
        movx @dptr, a
        ret
    """
    mem, _ = assemble(src)
    code = bytearray(0x8000)
    for addr, b in mem.items():
        code[addr] = b
    sim = Sim8051(bytes(code))
    sim.iram[0x36] = 0x01  # Source / UFP
    sim.call_func(0x7000)
    assert len(sim.tx_packets) == 1
    pkt = sim.tx_packets[0]
    assert pkt.header == 0x118F
    assert pkt.ndo == 1
    assert pkt.msg_type == 0x0F
    assert pkt.vdos == [0xFF018041]
    assert pkt.power_role == 1
    assert pkt.data_role_hw == 0
    assert sim.xdata[0x103E] & 1 == 0
    assert sim.iram[0x4B] & 1 == 1
