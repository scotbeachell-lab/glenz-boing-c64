; ---------------------------------------------------------------
;  Part: elven valley, multicolour FLI picture (PAL)
;
;  Writing $d011 on every raster line makes each one a badline, so the VIC
;  fetches new colours from another screen ($d018) for every line.
;  This leaves the CPU exactly 23 cycles per line. The first 3 columns
;  show rubbish colours and are kept black. Lines after 247 cannot be
;  badlines; fli/convert.py lets them share their colours.
;
;  VIC bank $4000: 8 screens, bitmap $6000. $8000: the real colours, copied
;  to the screens through fade tables in three waves (tables: pack.py).
; ---------------------------------------------------------------
!cpu 6502
!source "api.inc"
!ifndef FSHOW { FSHOW = 8 }     ; x 64 frames, 0 = stay forever
; Distance from the stable raster to the first line. One working value.
!ifndef PADF { PADF = 324 }
; Puts the last compare of irq1 right at the line change. One working value.
!ifndef SYNC { SYNC = 2 }
SRC     = $8000                 ; 8 screens, then the colour RAM
op      = $02
dummy   = $03

* = PART
        jmp init
        jmp doframe
        rts
        nop
        nop
        !byte FSHOW

init    ldx #0
        txa
        sta op
-       sta $d800,x
        sta $d900,x
        sta $da00,x
        sta $db00,x
        inx
        bne -
        rts

doframe lda op
        cmp #NOPS
        bne +
        jmp show                ; no fade out, a hard cut to the next part
+       jsr reveal
show    lda #$3b
        sta $d011
        lda #$d8
        sta $d016
        lda #$08
        sta $d018
        lda #0
        sta $d015
        lda $dd00
        and #$fc
        ora #$02
        sta $dd00
        lda #44
        sta $d012
        lda #<irq0
        sta $fffe
        lda #>irq0
        sta $ffff
        rts

; ---- colours of half a character row (4 screens), and the colour RAM
reveal  ldy op
        inc op
        lda oplo,y
        !for K, 0, 3 {
          sta rs+K*10+1
          sta rs+K*10+8
        }
        sta cs+1
        sta cd+1
        lda ophi,y
        and #$0f
        ora #>(SRC+$2000)
        sta cs+2
        eor #>(SRC+$2000)
        ora #$d8
        sta cd+2
        lda ophi,y
        ora #>SRC
        !for K, 0, 3 {
          sta rs+K*10+2
          eor #>SRC
          ora #$40
          sta rs+K*10+9
          eor #$40
          clc
          adc #(>SRC)+4
        }
        lda oplev,y
        clc
        adc #>fade
        !for K, 0, 3 {
          sta rs+K*10+6
        }
        sta cf+2
        ldx #36
rs      !for K, 0, 3 {          ; 10 bytes each
          lda SRC,x
          tay
          lda fade,y
          sta $4000,x           ; +7: opcode, +8/+9: address
        }
        dex
        bpl rs
        ldx #36
cs      lda SRC+$2000,x
        tay
cf      lda fade,y
cd      sta $d800,x
        dex
        bpl cs
        rts

; ---- stable raster: the second interrupt hits a row of nops
irq0    lda #<irq1
        sta $fffe
        lda #>irq1
        sta $ffff
        inc $d012
        lda #1
        sta $d019
        tsx
        cli
        !fill 40, $ea
irq1    txs
        lda #1
        sta $d019
        ldx #7
-       dex
        bne -
        !if SYNC & 1 { bit dummy }
        !fill SYNC/2-(SYNC&1), $ea
        lda $d012
        cmp $d012               ; read right at the line change
        beq stable
stable                          ; from here on without jitter
        !if PADF & 1 { bit dummy }
        ldx #0
        !fill (PADF%10)/2, $ea
        ldy #PADF/10
-       bit dummy               ; 10 cycles per round
        nop
        dey
        bne -
        jmp line
        !align 255,0
line    lda t18,x
        sta $d018
        lda t11,x
        sta $d011
        inx
        cpx #196
        bne line
        jmp CORE+3
!source "build/fli.inc"
!if * > $4000 { !error "code runs into the graphics" }
