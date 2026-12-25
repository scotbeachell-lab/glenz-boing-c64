; ---------------------------------------------------------------
;  GLENZ BOING - Amiga bouncing ball for the Commodore 64 (PAL)
;  ACME syntax.  See README.md
;
;  Ball   : 4x4 multicolour sprites (sprites 0-3, multiplexed x4)
;  Shadow : 4x4 hires sprites       (sprites 4-7), black on black. Keep
;           them enabled: the row change timing counts on 8 sprites
;  Glenz  : bit-pair = front facet plane | back facet plane
;
;  Each VIC bank ($4000 and $c000) holds:
;   +$0000 4 blank screens, different sprite pointers
;   +$1000 blank charset   +$1800 8 ball frames   +$3800 shadow
; ---------------------------------------------------------------
!cpu 6502
!to "build/boing.prg", cbm

YOFF    = 21            ; sprite height
XMIN    = 24
XMAX    = 248
SHADOWX = 18            ; shadow offset

xlo     = $02           ; ball x (9 bit not needed: max 248)
xdir    = $03
time    = $04           ; position in bounce table
frame   = $05           ; rotation 0-15
row     = $06
line    = $07           ; raster line of next row change
bad     = $08           ; !=0 : that line is a badline
msb     = $09
tmp     = $0a
snd     = $0b           ; sound countdown
sfreq   = $0c
dummy   = $0340
; Cycle tuning of the badline path (PAL, 63 cycles/line). Off by one = a
; torn sprite line; recheck if you touch irqrow.
PAD1    = 13
DLY     = 43
PAD2    = 1

* = $0801
        !word nextl
        !word 2026
        !byte $9e
        !text "2064"
        !byte 0
nextl   !word 0
* = $0810
start   sei
        cld
        ldx #$ff
        txs
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #0
        sta $d011
        sta $d015

        lda #$34                ; all RAM: move bank 2 under I/O + KERNAL
        sta $01
        ldy #0
        ldx #$40
cp      lda $8000,y
cpd     sta $c000,y
        iny
        bne cp
        inc cp+2
        inc cpd+2
        dex
        bne cp
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #$35                ; RAM + I/O
        sta $01

        ldx #0
        lda #0
col     sta $d800,x
        sta $d900,x
        sta $da00,x
        sta $db00,x
        inx
        bne col
        ldx #$18
        lda #0
sidclr  sta $d400,x
        dex
        bpl sidclr

        lda #0                  ; black border and background
        sta $d020
        sta $d021
        lda #10                 ; 01 front facet only  : light red
        sta $d025
        lda #2                  ; 11 front over back   : red
        sta $d026
        ldx #3
sc      lda #1                  ; 10 back facet only   : white
        sta $d027,x
        lda #0                  ; shadow               : black = invisible
        sta $d02b,x
        dex
        bpl sc
        lda #$0f
        sta $d01c               ; ball multicolour, shadow hires
        lda #$f0
        sta $d01b               ; shadow behind characters
        lda #0
        sta $d017
        sta $d01d
        lda #$c8
        sta $d016
        lda $dd02
        ora #3
        sta $dd02

        lda #$0f
        sta $d418
        lda #$09                ; voice 1: thud
        sta $d405
        lda #$0a                ; voice 2: noise slap
        sta $d40c
        lda #0
        sta $d406
        sta $d40d
        lda #$08
        sta $d403

        lda #120
        sta xlo
        lda #1
        sta xdir
        lda #32                 ; start at the top of the bounce
        sta time
        lda #0
        sta frame
        sta snd

        lda #251
        sta $d012
        lda #<irqmain
        sta $fffe
        lda #>irqmain
        sta $ffff
        lda #$1b
        sta $d011
        lda #1
        sta $d01a
        sta $d019
        cli
idle    jmp idle                ; keep exactly this: 0-2 cycles IRQ jitter
nmi     rti

; ---------------------------------------------------------------
; Bottom border: move, rotate, sound, set up sprite row 0
; ---------------------------------------------------------------
irqmain
        lda time
        clc
        adc #1
        and #63
        sta time
        bne nofloor
        lda #$0c
        jsr boing
nofloor
        lda xdir
        bmi left
        inc xlo
        inc frame
        lda xlo
        cmp #XMAX
        bcc moved
        bcs turn
left    dec xlo
        dec frame
        lda xlo
        cmp #XMIN+1
        bcs moved
turn    lda xdir
        eor #$fe                ; 1 <-> -1
        sta xdir
        lda #$14
        jsr boing
moved   lda frame
        and #15
        sta frame

        ; sprite x positions, with 9th bits collected in msb
        lda #0
        sta msb
        ldx #0
        ldy #0
setx    lda xlo
        clc
        adc xoff,x
        sta $d000,y
        ror msb                 ; carry = 9th bit, sprite 0 ends up in bit 0
        iny
        iny
        inx
        cpx #8
        bne setx
        lda msb
        sta $d010

        ; sprite row 0
        ldx time
        lda ytab,x
        sta $d001
        sta $d003
        sta $d005
        sta $d007
        sta $d009
        sta $d00b
        sta $d00d
        sta $d00f
        clc
        adc #YOFF
        sta line

        ; frames 0-7 are in bank $4000, 8-15 in bank $c000
        lda frame
        and #7
        asl
        asl
        asl
        asl
        clc
        adc #$60
        ldx frame
        cpx #8
        bcs hibank
        !for S, 0, 3 {
          !for C, 0, 3 {
            sta $4000+S*$400+$3f8+C
            adc #1              ; carry is clear here and stays clear
          }
        }
        lda #$02
        bne setbank
hibank  clc
        !for S, 0, 3 {
          !for C, 0, 3 {
            sta $c000+S*$400+$3f8+C
            adc #1
          }
        }
        lda #$00
setbank sta tmp
        lda $dd00
        and #$fc
        ora tmp
        sta $dd00
        lda #$04
        sta $d018
        lda #$ff
        sta $d015

        jsr sound

        lda #1
        sta row
        lda #<irqrow
        sta $fffe
        lda #>irqrow
        sta $ffff
        jmp nextrow

; ---------------------------------------------------------------
; Sprite row change. Runs 7 lines ahead of the seam.
; All 8 pointers switch at once by selecting another screen, which
; has to hit the seam line between the sprite fetches (cycle 11-57).
; If the seam is a badline only cycles 12-14 are usable, so that
; path is cycle exact.
; ---------------------------------------------------------------
!align 255,0
irqrow  lda line                ; new y may be written while row is shown
        sta $d001
        sta $d003
        sta $d005
        sta $d007
        sta $d009
        sta $d00b
        sta $d00d
        sta $d00f
        ldy row
        ldx d018tab,y
        lda bad
        bne exact
        lda line
wait    cmp $d012
        bne wait
        stx $d018
        jmp rowdone

exact   !fill PAD1, $ea
        inc dummy               ; writes run on during sprite DMA: absorbs jitter
        ldy #DLY
dl      dey
        bne dl
        !fill PAD2, $ea
        stx $d018
rowdone
        lda line
        clc
        adc #YOFF
        sta line
        inc row
        lda row
        cmp #4
        bcc nextrow
        lda #<irqmain
        sta $fffe
        lda #>irqmain
        sta $ffff
        lda #251
        sta $d012
        lda #1
        sta $d019
        rti

nextrow lda #0                  ; is the seam a badline? (line & 7 == 3)
        sta bad
        lda line
        and #7
        cmp #3
        bne +
        inc bad
+       lda line
        sec
        sbc #7
        sta $d012
        lda #1
        sta $d019
        rti

; ---------------------------------------------------------------
boing   sta sfreq               ; A = start pitch
        lda #14
        sta snd
        lda #0
        sta $d404
        sta $d40b
        sta $d408
        lda #$1c
        sta $d408
        lda #$81
        sta $d40b
        lda #$11
        sta $d404
        rts

sound   lda snd
        beq +
        dec snd
        lda sfreq
        sta $d401
        sec
        sbc #1
        cmp #3
        bcc ++
        sta sfreq
++      lda snd
        cmp #11
        bne +
        lda #$80                ; release slap, then thud
        sta $d40b
        lda #$10
        sta $d404
+       rts

xoff    !byte 0,24,48,72,SHADOWX,SHADOWX+24,SHADOWX+48,SHADOWX+72
d018tab !byte $04,$14,$24,$34
ytab    !bin "build/ytab.bin"

* = $4000
        !bin "build/bank0.bin"
* = $8000
        !bin "build/bank1.bin"
