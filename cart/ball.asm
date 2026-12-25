; ---------------------------------------------------------------
;  Part: glenz ball, 4x4 multicolour sprites multiplexed over 4 rows.
;  $4000 and $c000: 4 blank screens (sprite pointers), blank charset at
;  +$1000, 8 ball frames at +$1800, shadow sprites at +$3800.
;  The shadow is black, but keep it on: the row change timing counts on
;  8 sprites per line. More about that in ../README.md
; ---------------------------------------------------------------
!cpu 6502
!source "api.inc"
!ifndef SHOW { SHOW = 8 }  ; x 64 frames = bounces

YOFF    = 21
XMIN    = 24
XMAX    = 248
SHADOWX = 18
xlo     = $02
xdir    = $03
time    = $04
frame   = $05
row     = $06
line    = $07
bad     = $08
msb     = $09
tmp     = $0a
dummy   = $0340
; cycle tuning of the badline path (PAL). Off by one = torn sprite line
PAD1    = 13
DLY     = 43
PAD2    = 1

* = PART
        jmp init
        jmp doframe
        rts
        nop
        nop
        !byte SHOW

init    ldx #3
        lda #0
-       sta $d02b,x             ; shadow black = invisible
        dex
        bpl -
        sta $d017
        sta $d01d
        sta frame
        lda #$0f
        sta $d01c
        lda #$f0
        sta $d01b
        lda #120
        sta xlo
        lda #1
        sta xdir
        lda #32                 ; top of the bounce
        sta time
        rts

doframe lda #$1b
        sta $d011
        lda #$c8
        sta $d016
        jsr ballcol
        lda time
        clc
        adc #1
        and #63
        sta time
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

        lda #1
        sta row
        lda #<irqrow
        sta $fffe
        lda #>irqrow
        sta $ffff

; set the interrupt for the next row change
setrow  lda #0                  ; is the seam a badline? (line & 7 == 3)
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
        rts

; Sprite row change. Runs 7 lines ahead of the seam. All 8 pointers switch
; at once by selecting another screen, between the sprite fetches (cycle
; 11-57). On a badline only one cycle works, so that path is cycle exact.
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
        bcs last
        jsr setrow
        lda #1
        sta $d019
        rti
last    jmp CORE+3

ballcol ldx level
        lda ballf,x             ; 01 front facet only : light red
        sta $d025
        lda ballo,x             ; 11 front over back  : red
        sta $d026
        lda ballb,x             ; 10 back facet only  : white
        sta $d027
        sta $d028
        sta $d029
        sta $d02a
        rts
ballf   !byte 10,8,2,9,0,0
ballo   !byte 2,2,9,9,0,0
ballb   !byte 1,15,12,11,11,0

xoff    !byte 0,24,48,72,SHADOWX,SHADOWX+24,SHADOWX+48,SHADOWX+72
d018tab !byte $04,$14,$24,$34
ytab    !bin "../build/ytab.bin"
