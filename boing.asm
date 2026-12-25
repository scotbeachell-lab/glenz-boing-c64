; ---------------------------------------------------------------
;  GLENZ BOING - Amiga bouncing ball for the Commodore 64 (PAL)
;  ACME syntax.  See README.md
;
;  Ball   : 4x4 multicolour sprites (sprites 0-3, multiplexed x4)
;  Shadow : 4x4 hires sprites       (sprites 4-7), black on black. Keep
;           them enabled: the row change timing counts on 8 sprites
;  Glenz  : bit-pair = front facet plane | back facet plane
;
;  Logo   : tech-tech, see the part at $2800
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
                        ; keep $f8-$ff free for the music player
MUSIC   = $1000         ; +0 init, +3 play (once per frame)
phase   = $0b           ; see fade tables
level   = $0c           ; 0 = full brightness ... 5 = black
tick    = $0d
count   = $0e
wave1   = $0f
wave2   = $10
src     = $12           ; init only
dst     = $14
dummy   = $0340
buf18   = $0380         ; $d018 per logo line
buf16   = $03c0         ; $d016 per logo line

!ifndef SHOW { SHOW = 8 }  ; how long each part is shown, x 64 frames
FADE    = 6             ; frames per fade step
LTOP    = 127           ; first raster line of the logo
LDLY    = 21            ; logo timing, see irqlogo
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
        jsr logoinit
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #$35                ; RAM + I/O
        sta $01

        ldx #$18
        lda #0
sidclr  sta $d400,x
        dex
        bpl sidclr

        lda #0                  ; black border and background
        sta $d020
        sta $d021
        ldx #3
        lda #0                  ; shadow : black = invisible
sc      sta $d02b,x
        dex
        bpl sc
        sta level
        sta phase
        sta tick
        sta wave1
        sta wave2
        lda #SHOW
        sta count
        jsr ballcol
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

        lda #0                  ; some players expect clean zero page
        ldx #7
zpclr   sta $f8,x
        dex
        bpl zpclr
        lda #0                  ; first tune
        tax
        tay
        jsr MUSIC

        lda #120
        sta xlo
        lda #1
        sta xdir
        lda #32                 ; start at the top of the bounce
        sta time
        lda #0
        sta frame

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
; Bottom border: move, rotate, music, set up sprite row 0
; ---------------------------------------------------------------
irqmain
        lda phase
        cmp #2
        bcc ball
        cmp #5
        bcs ball
        jmp logomain
ball    lda #$1b                ; undo what the logo part changed
        sta $d011
        lda #$c8
        sta $d016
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

        jsr MUSIC+3
        jsr ballcol
        jsr timing
        lda phase
        cmp #2
        bne +
        jmp logoon              ; ball has just gone black
+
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

xoff    !byte 0,24,48,72,SHADOWX,SHADOWX+24,SHADOWX+48,SHADOWX+72
d018tab !byte $04,$14,$24,$34
ytab    !bin "build/ytab.bin"

!if * > MUSIC { !error "code runs into the music" }
* = MUSIC
        !bin "build/music.bin"
; ---------------------------------------------------------------
; LUNARJETMAN tech-tech
; ---------------------------------------------------------------
!if * > $2800 { !error "music runs into the logo" }
* = $2800
logosrc !bin "build/logo.bin"           ; 6 rows x 40 chars

; Phases: 0 ball, 1 ball out, 2 logo in, 3 logo, 4 logo out, 5 ball in
timing  inc tick
        lda phase
        beq hold
        cmp #3
        beq hold
        lda tick
        cmp #FADE
        bcc tdone
        lda #0
        sta tick
        lda phase
        cmp #1
        beq out
        cmp #4
        beq out
        dec level               ; fading in
        bne tdone
        beq next
out     inc level
        lda level
        cmp #5
        bcc tdone
next    lda #0
        sta tick
        lda #SHOW
        sta count
        inc phase
        lda phase
        cmp #6
        bcc tdone
        lda #0
        sta phase
tdone   rts
hold    lda tick
        and #63
        bne tdone
        dec count
        bne tdone
        beq next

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

logocol ldx level
        lda logo1,x
        sta $d022
        lda logo2,x
        sta $d023
        lda logo3,x             ; colour RAM, +8 = multicolour
        ldx #119
-       sta $d800+LROW*40,x
        sta $d800+LROW*40+120,x
        dex
        bpl -
        rts
logo1   !byte 14,14,4,6,6,0
logo2   !byte 6,6,6,6,0,0
logo3   !byte 8+1,8+3,8+3,8+4,8+6,8+0

LROW    = 9
; Runs with all RAM visible. Bank $8000 is free once the ball frames have
; been moved to $c000: screen at $8000 and 5 charsets, each holding the
; logo one more character to the right. ($9000-$9fff shows the char ROM.)
logoinit
        lda #255                ; char 255 is blank
        ldx #0
-       sta $8000,x
        sta $8100,x
        sta $8200,x
        sta $8300,x
        inx
        bne -
-       txa
        sta $8000+LROW*40,x
        inx
        cpx #240
        bne -
        ldx #4
lcset   lda cshi,x
        sta dst+1
        lda #0
        sta dst
        ldy #0
        sty tmp
        lda #8
        sta count
        lda #0
-       sta (dst),y
        iny
        bne -
        inc dst+1
        dec count
        bne -
        lda cshi,x
        sta dst+1
        txa                     ; shift by x characters
        asl
        asl
        asl
        sta dst
        lda #<logosrc
        sta src
        lda #>logosrc
        sta src+1
        lda #7
        sta count
-       lda (src),y
        sta (dst),y
        iny
        bne -
        inc src+1
        inc dst+1
        dec count
        bne -
-       lda (src),y             ; 7.5 pages
        sta (dst),y
        iny
        bpl -
        dex
        bpl lcset
        rts
cshi    !byte $88,$a0,$a8,$b0,$b8

; switch the display from ball to logo, everything is black
logoon  lda #0
        sta $d015
        lda $dd00
        and #$fc
        ora #$01
        sta $dd00
        lda #$02
        sta $d018
        lda #$1f                ; 4 pixels down: vertically centred
        sta $d011
        jsr logocol
        jsr waves
        jmp logoirq

; bottom border while the logo is shown
logomain
        jsr MUSIC+3
        jsr logocol
        jsr waves
        jsr timing              ; phase 5: ball takes over next frame
logoirq lda #LTOP-2
        sta $d012
        lda #<irqlogo
        sta $fffe
        lda #>irqlogo
        sta $ffff
        lda #1
        sta $d019
        rti

waves   inc wave1
        inc wave1
        lda wave2
        sec
        sbc #3
        sta wave2
        lda wave1
        sta src
        lda wave2
        sta src+1
        ldx #0
-       ldy src
        lda sine1,y
        ldy src+1
        clc
        adc sine2,y
        tay                     ; 0-39 pixels to the right
        lda t16,y
        sta buf16,x
        lda t18,y
        sta buf18,x
        lda src
        clc
        adc #3
        sta src
        lda src+1
        clc
        adc #7
        sta src+1
        inx
        cpx #48
        bne -
        rts

; Shift every raster line on its own: $d018 picks one of 5 charsets
; (steps of 8 pixels), $d016 does the fine scroll. The four instructions
; take 16 cycles and run across the end of each line. On badlines the CPU
; only gets 20 cycles, on the others 63.
!align 255,0
irqlogo ldx #LDLY
-       dex
        bne -
        !for L, 0, 47 {
          lda buf18+L
          sta $d018
          lda buf16+L
          sta $d016
          !if L % 8 = 0 {
            nop
            nop
          } else {
            !fill 22, $ea
            bit src
          }
        }
        lda #<irqmain
        sta $fffe
        lda #>irqmain
        sta $ffff
        lda #251
        sta $d012
        lda #1
        sta $d019
        rti

!align 255,0
sine1   !bin "build/sines.bin"
sine2   = sine1+256
t16     !for K, 0, 4 { !for F, 0, 7 { !byte $d8+F } }
t18     !byte $02,$02,$02,$02,$02,$02,$02,$02, $08,$08,$08,$08,$08,$08,$08,$08
        !byte $0a,$0a,$0a,$0a,$0a,$0a,$0a,$0a, $0c,$0c,$0c,$0c,$0c,$0c,$0c,$0c
        !byte $0e,$0e,$0e,$0e,$0e,$0e,$0e,$0e
!if * > $4000 { !error "logo code runs into the graphics" }

* = $4000
        !bin "build/bank0.bin"
* = $8000
        !bin "build/bank1.bin"
