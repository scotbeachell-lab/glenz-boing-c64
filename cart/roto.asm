; ---------------------------------------------------------------
;  Part: rotozoomer, 40x50 chunky pixels in 16 colours, 50 frames per second
;
;  Hires bitmap whose cells are half set, half clear: the colour byte of a
;  cell is two pixels of 8x4. roto/render.py calculates the frames, which are
;  copied from the cartridge. Runs from the cartridge only.
;
;  First half turn:  VIC bank $4000, screens $4000/$4400, bitmap $6000
;  Second half turn: the same frames backwards, so turned by 180 degrees, in
;  VIC bank $8000 (RAM under the cartridge) where the bitmap is inverted.
; ---------------------------------------------------------------
!cpu 6502
!source "api.inc"
!source "build/roto.inc"        ; FRAMES, BANK
!ifndef RSHOW { RSHOW = 0 }     ; x 64 frames, 0 = stay forever

frame   = $02
half    = $03                   ; 0 or $ff
buf     = $04                   ; 0 or 4: screen drawn last
speed   = $05                   ; gathers speed at the start
acc     = $06
newdd00 = $07
newd018 = $08

* = PART
        jmp init
        jmp doframe
        rts
        nop
        nop
        !byte RSHOW

init    lda #0
        sta frame
        sta half
        sta buf
        sta speed
        sta acc
        tax
        ldy #32
fill    txa                     ; rows 0-3 / 4-7 of every cell
        and #4
        beq +
        lda #$ff
+
b2      sta $a000,x
        eor #$ff
b1      sta $6000,x
        inx
        bne fill
        inc b1+2
        inc b2+2
        dey
        bne fill
        lda #$60                ; for the next time round
        sta b1+2
        lda #$a0
        sta b2+2
        jmp draw

doframe lda $dd00
        and #$fc
        ora newdd00
        sta $dd00
        lda newd018
        sta $d018
        lda #$c8
        sta $d016
        lda #$3b
        sta $d011
        lda #0
        sta $d015
        lda level               ; stand still during the fade time
        bne ++
        lda speed
        cmp #$fe
        beq +
        inc speed
        inc speed
        clc
        adc acc
        sta acc
        bcc ++
+       inc frame
        lda frame
        cmp #FRAMES
        bne +
        lda #0
        sta frame
        lda half
        eor #$ff
        sta half
+       jmp draw
++      rts

draw    lda buf
        eor #4
        sta buf
        asl
        asl
        ora #$08                ; screen 0 or 1, bitmap at +$2000
        sta newd018
        lda frame
        lsr
        lsr
        lsr
        lsr
        clc
        adc #BANK
        sta $de00
        lda frame
        and #15
        asl
        asl
        ora #$80
        tax                     ; high byte of the frame
        lda #$07
        sta $de02
        lda #$37
        sta $01
        bit half
        bpl fwd
        jmp back

fwd     lda #2
        sta newdd00
        stx f0+2
        stx f1+2
        inx
        stx f2+2
        inx
        stx f3+2
        lda buf
        ora #$40
        tax
        stx t0+2
        stx t1+2
        inx
        stx t2+2
        inx
        stx t3+2
        ldx #249
f0      lda $8000,x
t0      sta $4000,x
f1      lda $8000+250,x
t1      sta $4000+250,x
f2      lda $8000+500,x
t2      sta $4000+500,x
f3      lda $8000+750,x
t3      sta $4000+750,x
        dex
        cpx #$ff
        bne f0
        jmp done

back    lda #1
        sta newdd00
        stx g0+2
        stx g1+2
        inx
        stx g2+2
        inx
        stx g3+2
        lda buf
        ora #$80
        tax
        stx u3+2
        stx u2+2
        inx
        stx u1+2
        inx
        stx u0+2
        ldx #249
        ldy #0
g0      lda $8000,x
u0      sta $8000+750,y
g1      lda $8000+250,x
u1      sta $8000+500,y
g2      lda $8000+500,x
u2      sta $8000+250,y
g3      lda $8000+750,x
u3      sta $8000,y
        iny
        dex
        cpx #$ff
        bne g0
done    lda #$35
        sta $01
        lda #$04
        sta $de02
        rts
!if * > $4000 { !error "code runs into the graphics" }
