; =============================================================================
; Baseus BS-OH102 (VIA Labs VL103 FW 138.81.2.38)
; Profile: pd-dp-fixes-15v5w
;   All modules from `pd-dp-fixes` PLUS configurable 15.0 V fixed-PDO hub
;   power reserve adjustment (5.0 W reserve instead of stock 18.0 W on >= 2.60 A
;   15 V sources; all 5 V / 9 V / 20 V / < 2.60 A 15 V / APDO PDOs remain stock).
; =============================================================================

.org 0x7000
reset_veneer:
    clr a
    mov dptr, #0x2be2
    movx @dptr, a
    mov dptr, #0x2a28
    ljmp 0x586b

.org 0x7010
boot_veneer:
    clr a
    mov dptr, #0x2be2
    movx @dptr, a
    ljmp 0x1599

.org 0x7100
drp_source_first:
    mov a, 0x46
    cjne a, #0x03, drp_not3
    sjmp drp_unattached
drp_not3:
    cjne a, #0x06, drp_done
drp_unattached:
    mov r0, #0x75
    mov a, @r0
    cjne a, #0x05, drp_no_charger
    mov a, 0x2f
    orl a, 0x30
    jz drp_not_ready
    mov a, 0x44
    cjne a, #0x05, drp_to_source
    mov a, 0x46
    cjne a, #0x03, drp_done
    mov 0x45, #0x06
    sjmp drp_done
drp_to_source:
    setb 0x3a
    mov 0x41, #0x08
    mov 0x44, #0x05
    mov 0x45, #0x06
    sjmp drp_done
drp_not_ready:
    mov a, 0x44
    cjne a, #0x05, drp_stock
    sjmp drp_revert
drp_stock:
    jb 0x3a, drp_done
    setb 0x3a
    mov 0x41, #0x08
    mov 0x44, #0x04
    mov 0x45, #0x03
    sjmp drp_done
drp_no_charger:
    mov a, 0x44
    cjne a, #0x05, drp_done
drp_revert:
    clr 0x3a
    mov 0x41, #0x08
    mov 0x44, #0x04
    mov 0x45, #0x03
drp_done:
    ljmp 0x191a

.org 0x7180
dp_status_clean_hpd:
    mov a, 0x36
    jnb 0xe0, dp_st_stock
    jnb 0x03, dp_st_stock
    mov dptr, #0x2944
    movx a, @dptr
    jnb 0xe7, dp_st_stock
    anl a, #0x7f
    movx @dptr, a
    mov dptr, #0x2945
    movx a, @dptr
    anl a, #0xfe
    movx @dptr, a
    mov a, #0x01
    mov dptr, #0x294a
    movx @dptr, a
    mov dptr, #0x2949
    movx @dptr, a
    mov dptr, #0x2be2
    movx @dptr, a
    clr 0x1b
dp_st_stock:
    ljmp 0x342b

.org 0x7200
dp_hpd_gate_guard:
    lcall dp_hpd_wake_pump
    mov dptr, #0x2a39
    movx a, @dptr
    ljmp 0x13c7

dp_hpd_wake_pump:
    mov dptr, #0x2be2
    movx a, @dptr
    jz pump_ret
    jnb 0x38, pump_ret
    jnb 0x25, pump_ret
    jb 0x1b, pump_ret
    mov dptr, #0x0070
    movx a, @dptr
    jnb 0xe7, pump_ret
    mov dptr, #0x2beb
    movx a, @dptr
    jnz pump_ret
    clr a
    mov dptr, #0x2be2
    movx @dptr, a
    mov dptr, #0x2944
    movx a, @dptr
    orl a, #0x80
    movx @dptr, a
    mov a, #0x02
    mov dptr, #0x294a
    movx @dptr, a
    mov dptr, #0x2949
    movx @dptr, a
    setb 0x21
    setb 0x1b
pump_ret:
    ret

; -----------------------------------------------------------------------------
; 0x7280: 15.0 V Fixed-PDO 5.0 W Power Reserve Wrapper (hooks 0x2FCC & 0x2FD3)
; Intercepts stock 0x2887 reserve-current division calls for Fixed 15.0 V PDOs
; (voltage = 0x012C * 50 mV = 15.0 V) with source current >= 2.60 A (0x0104):
;   - current >= 2.94 A (e.g., 15 V / 3.00 A 45 W PSU) -> 5.0 W reserve (0x0032)
;     yielding 15.0 V / 2.67 A (~40 W) upstream instead of stock 15.0 V / 1.80 A
;   - 2.60 A <= current <= 2.93 A -> caps reserve so upstream remains >= 2.60 A
; All other voltages (5 V, 9 V, 20 V), < 2.60 A 15 V PDOs, and PPS/APDOs
; remain 100% stock.
; -----------------------------------------------------------------------------
.org 0x7280
power_reserve_15v:
    push 0x82
    push 0x83
    push 0xf0
    push 0x13
    push 0x14
    push 0x00
    mov a, 0x67
    clr c
    subb a, #0x07
    jnc pwr_do_call         ; PDO index bounds guard (< 7)
    mov a, 0x67
    mov 0xf0, #0x07
    mul ab
    add a, #0x68
    mov 0x82, a
    clr a
    addc a, #0x28
    mov 0x83, a             ; DPTR = 0x2868 + pdo_idx * 7
    movx a, @dptr
    anl a, #0xc0            ; Fixed supply PDO (type 0) only
    jnz pwr_do_call
    inc dptr
    inc dptr
    inc dptr                ; +3: voltage high byte (50 mV units)
    movx a, @dptr
    cjne a, #0x01, pwr_do_call
    inc dptr                ; +4: voltage low byte (0x012C = 300 = 15.0 V)
    movx a, @dptr
    cjne a, #0x2c, pwr_do_call
    inc dptr                ; +5: current high byte (10 mA units)
    movx a, @dptr
    mov r0, a
    inc dptr                ; +6: current low byte
    movx a, @dptr
    clr c
    subb a, #0x04           ; compare against 0x0104 (260 = 2.60 A)
    mov 0xf0, a
    mov a, r0
    subb a, #0x01
    jc pwr_do_call          ; < 2.60 A -> 100% stock
    jnz pwr_set_5w
    mov a, 0xf0
    clr c
    subb a, #0x22           ; >= 2.94 A (260 + 34 = 294) -> full 5.0 W reserve
    jnc pwr_set_5w
    mov a, 0xf0             ; delta_10mA * 1.5 -> reserve in 0.1 W units
    mov 0xf0, #0x03
    mul ab
    clr c
    rrc a
    mov 0x13, #0x00
    mov 0x14, a
    sjmp pwr_do_call
pwr_set_5w:
    mov 0x13, #0x00
    mov 0x14, #0x32         ; 50 * 0.1 W = 5.0 W reserve
pwr_do_call:
    pop 0x00
    lcall 0x2887
    pop 0x14
    pop 0x13
    pop 0xf0
    pop 0x83
    pop 0x82
    ret
