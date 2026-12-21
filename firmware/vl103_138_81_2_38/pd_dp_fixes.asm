; =============================================================================
; Baseus BS-OH102 (VIA Labs VL103 FW 138.81.2.38)
; Profile: pd-dp-fixes (Pure USB-C PD 3.0 & VESA DP Alt Mode Improvements)
; =============================================================================
; Target stock VL103 image (user-supplied, never redistributed here):
;   SHA-256:    fedf2a43c9cf8b8dfbad6e773d9af59e6a5ff7417d53ce0b260d94f615e8fd56
;   CRC-16/USB: 0x6111
;   Code cave:  0x7000..0x7FFD (erased 0xFF in stock image)
;
; Modules included (100% standards-based USB-C PD 3.0 / DisplayPort Alt Mode):
;   1. 0x7000 / 0x7010: Boot & PD-reset state clear veneers (XDATA 0x2BE2)
;   2. 0x7100 (hook 0x18FB): Source-preferred DRP attach policy when Port B
;      has an active external PD power contract (@0x75 == 0x05, 0x2F|0x30 != 0)
;   3. 0x7180 (hook 0x0F46): Clean DP Status Update initial HPD state (0x1A)
;      in Source+PD3 when a display is already asserted High, preventing stale
;      HPD High from hiding the HPD rising edge on hot-replugs
;   4. 0x7200 (hook 0x13C3): Post-DP-Configure 300 ms HPD-gate safe Attention
;      pump that holds pending HPD High re-assertion until XDATA[0x0070].7 == 1
;      (preventing silent DP Attention drops in stock 0x1451..0x1457)
;
; Private XDATA state (verified unused in stock 138.81.2.38):
;   XDATA[0x2BE2] = HPD_REARM_PEND (1 when clean HPD rising edge is pending)
; =============================================================================

; -----------------------------------------------------------------------------
; 0x7000: PD Reset Veneer (replaces 4 bytes at 0x5867: E4 90 2A 28)
; -----------------------------------------------------------------------------
.org 0x7000
reset_veneer:
    clr a
    mov dptr, #0x2be2       ; HPD_REARM_PEND = 0
    movx @dptr, a
    mov dptr, #0x2a28       ; replay exact stock bytes at 0x5867..0x586A
    ljmp 0x586b

; -----------------------------------------------------------------------------
; 0x7010: Post-Boot Veneer (replaces 3 bytes at 0x5ABA: 02 15 99)
; -----------------------------------------------------------------------------
.org 0x7010
boot_veneer:
    clr a
    mov dptr, #0x2be2       ; HPD_REARM_PEND = 0
    movx @dptr, a
    ljmp 0x1599

; -----------------------------------------------------------------------------
; 0x7100: Source-First Port A DRP Policy (replaces JB 0x3A, 0x191A at 0x18FB)
;   - When Port A is unattached (0x46 == 0x03 or 0x06):
;       * External PD power negotiated on Port B (@0x75==0x05, 0x2F|0x30!=0):
;           Source-preferred DRP (0x44=0x05), wait in Unattached.SRC (0x45=0x06)
;       * Charger attached without contract yet (@0x75==0x05, 0x2F|0x30==0):
;           Keep/revert to stock Sink-first DRP (0x44=0x04, 0x45=0x03)
;       * No external charger (@0x75!=0x05):
;           Revert to stock Sink-first DRP (clear 0x3A, 0x44=0x04, 0x45=0x03)
; -----------------------------------------------------------------------------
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
    mov a, 0x46             ; already source-first: push Unattached.SNK back to SRC
    cjne a, #0x03, drp_done
    mov 0x45, #0x06
    sjmp drp_done
drp_to_source:
    setb 0x3a
    mov 0x41, #0x08
    mov 0x44, #0x05         ; Source-preferred DRP (bit2 DRP | bit0 SRC)
    mov 0x45, #0x06         ; Unattached.SRC (advertise Rp)
    sjmp drp_done
drp_not_ready:
    mov a, 0x44
    cjne a, #0x05, drp_stock
    sjmp drp_revert
drp_stock:
    jb 0x3a, drp_done       ; replay original stock block 0x190F..0x1917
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

; -----------------------------------------------------------------------------
; 0x7180: Clean DP Status Update Initial HPD State (replaces LCALL 0x342B @ 0x0F46)
; In Source+PD3, if HPD is already latched High in XDATA[0x2944].7 during
; DP Status Update, clear it to HPD Low (0x1A) and arm XDATA[0x2BE2]=1 so
; dp_hpd_wake_pump emits a clean HPD Low -> High DP Attention (0x9A) after
; DP Configure and the 300 ms HPD-enable gate (XDATA[0x0070].7 == 1).
; If no display is attached (HPD already Low) or in Sink / PD2 mode, passes
; through 100% stock.
; -----------------------------------------------------------------------------
.org 0x7180
dp_status_clean_hpd:
    mov a, 0x36
    jnb 0xe0, dp_st_stock   ; Bus-powered Sink -> 100% stock
    jnb 0x03, dp_st_stock   ; PD 2.0 -> 100% stock
    mov dptr, #0x2944       ; DP_STATE
    movx a, @dptr
    jnb 0xe7, dp_st_stock   ; HPD already Low (no monitor) -> 100% stock
    anl a, #0x7f            ; clear HPD High -> DP Status Update replies 0x1A
    movx @dptr, a
    mov dptr, #0x2945       ; DP_STATE2 (clear IRQ_HPD)
    movx a, @dptr
    anl a, #0xfe
    movx @dptr, a
    mov a, #0x01
    mov dptr, #0x294a       ; HPD_CODE = 1 (Low)
    movx @dptr, a
    mov dptr, #0x2949       ; HPD_PREV = 1 (Low)
    movx @dptr, a
    mov dptr, #0x2be2       ; HPD_REARM_PEND = 1
    movx @dptr, a
    clr 0x1b                ; clear stale HPD Attention before DP Configure
dp_st_stock:
    ljmp 0x342b

; -----------------------------------------------------------------------------
; 0x7200: Src_Ready 300 ms HPD-Gate Safe Attention Guard (replaces 4B @ 0x13C3)
; Stock 0x1451..0x1457 clears bit 0x1B whenever XDATA[0x0070].7 == 0 (the first
; 300 ms after DP Configure). This pump waits for:
;   - HPD_REARM_PEND (XDATA[0x2BE2]) == 1
;   - DP Alt Mode active (bit 0x38 == 1)
;   - Stock ~100 ms Attention debounce open (bit 0x25 == 1)
;   - No prior Attention pending (bit 0x1B == 0)
;   - 300 ms HPD-enable gate open (XDATA[0x0070].7 == 1)
;   - PD TX queue idle (XDATA[0x2BEB] == 0)
; before asserting HPD High (0x9A) and setting bit 0x1B.
; -----------------------------------------------------------------------------
.org 0x7200
dp_hpd_gate_guard:
    lcall dp_hpd_wake_pump
    mov dptr, #0x2a39       ; replay exact stock bytes at 0x13C3..0x13C6
    movx a, @dptr
    ljmp 0x13c7

dp_hpd_wake_pump:
    mov dptr, #0x2be2       ; HPD_REARM_PEND
    movx a, @dptr
    jz pump_ret
    jnb 0x38, pump_ret      ; wait for DP Configure (DP Active)
    jnb 0x25, pump_ret      ; wait for stock Attention debounce window
    jb 0x1b, pump_ret       ; wait for prior Attention to drain
    mov dptr, #0x0070       ; 300 ms HPD-enable gate (set by stock 0x19AB)
    movx a, @dptr
    jnb 0xe7, pump_ret      ; hold until t >= 300 ms so 0x1457 cannot drop bit 0x1B
    mov dptr, #0x2beb       ; wait for PD TX queue idle
    movx a, @dptr
    jnz pump_ret
    clr a
    mov dptr, #0x2be2       ; consume HPD_REARM_PEND
    movx @dptr, a
    mov dptr, #0x2944       ; DP_STATE
    movx a, @dptr
    orl a, #0x80            ; assert HPD High (0x9A)
    movx @dptr, a
    mov a, #0x02
    mov dptr, #0x294a       ; HPD_CODE = 2 (High)
    movx @dptr, a
    mov dptr, #0x2949       ; HPD_PREV = 2 (High)
    movx @dptr, a
    setb 0x21               ; HPD High status flag
    setb 0x1b               ; trigger stock DP Attention TX -> 0x2BEB = 0xAF
pump_ret:
    ret
