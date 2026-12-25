; ---------------------------------------------------------------
;  Part: ball in a room of bending grids, 50 frames per second.
;  grid/sim.py simulates it, pack.py turns the difference between each two
;  frames into code (lda #value, sta address ...) that runs directly from the
;  cartridge. That code also draws the sprites and sets their positions.
;
;  VIC bank $4000: colours $4000, sprites $4400, bitmap $6000.
;  The back wall is a scroller: its blocks are single character cells, and
;  the background colour of a cell lights the whole block.
;  Sprites 0-3 ball, 4 its shadow. Runs from the cartridge only.
; ---------------------------------------------------------------
!cpu 6502
!source "api.inc"
!source "build/grid.inc"        ; FRAMES
!ifndef GSHOW { GSHOW = 0 }     ; 0 = stay forever

ptr     = $02
left    = $04                   ; frames until the loop restarts, 16 bit
run     = $06
shown   = $07                   ; fade level being drawn
cell    = $08                   ; progress of recolouring, 250 = done
ftab    = $09                   ; colour table of this level
text    = $0a                   ; next column of the scroller
wait    = $0c
SPEED   = 4                     ; frames per block
TEXT    = $8000                 ; columns made by font.py from scroll.txt
lit     = $0400                 ; 7 rows x 20 blocks: 4 = lit
glow    = $0500                 ; brightness 0-3 of each block
ready   = $0600                 ; colours for the next frame
WALL    = $4000+7*40+10         ; colour cell of the first block

* = PART
        jmp init
        jmp doframe
        rts
        nop
        nop
        !byte GSHOW

init    ldx #10                 ; sprite registers of the first frame
-       lda regs,x
        ldy regadr,x
        sta $d000,y
        dex
        bpl -
        lda #0
        sta $d017
        sta run
        lda #$10
        sta $d01d               ; wide shadow, behind the grid lines
        sta $d01b
        lda #$0f
        sta $d01c
        lda #$ff
        sta shown
        ldx #139
        lda #0
-       sta lit,x
        sta glow,x
        pha
        lda #$60
        sta ready,x
        pla
        dex
        cpx #$ff
        bne -
        lda #<TEXT
        sta text
        lda #>TEXT
        sta text+1
        lda #SPEED
        sta wait
        ; fall through
rewind  lda #<table
        sta ptr
        lda #>table
        sta ptr+1
        lda #<FRAMES
        sta left
        lda #>FRAMES
        sta left+1
        rts

doframe lda #$3b
        sta $d011
        lda #$c8
        sta $d016
        lda #$08
        sta $d018
        lda $dd00
        and #$fc
        ora #$02
        sta $dd00
        lda #$1f
        sta $d015
        ldx level
        lda colw,x
        sta $d027
        sta $d028
        sta $d029
        sta $d02a
        lda colr,x
        sta $d025
        lda coll,x
        sta $d026
        lda cols,x
        sta $d02b

        lda run
        bne +
        lda level               ; stand still while fading in
        bne ++
        lda cell
        cmp #250
        bne ++
        inc run
+       jsr play
        lda level
        bne ++                  ; the fade takes over the colours
        jsr scroll
++
        ; fading: recolour 200 cells per frame
        lda level
        cmp shown
        beq +
        sta shown
        asl
        asl
        asl
        asl
        adc #<fade              ; page aligned, carry clear
        sta rc0+1
        sta rc1+1
        sta rc2+1
        sta rc3+1
        lda #0
        sta cell
+       ldx cell
        cpx #250
        beq ++
        lda #50
        sta ftab
-       ldy base,x
rc0     lda fade,y
        sta $4000,x
        ldy base+250,x
rc1     lda fade,y
        sta $4000+250,x
        ldy base+500,x
rc2     lda fade,y
        sta $4000+500,x
        ldy base+750,x
rc3     lda fade,y
        sta $4000+750,x
        inx
        dec ftab
        bne -
        stx cell
++      rts

; ---- scroller: show the colours prepared in the last frame, well ahead of
; the raster beam, then prepare the next ones
scroll  ldx #19
-       !for R, 0, 6 {
          lda ready+R*20,x
          sta WALL+R*40,x
        }
        dex
        bpl -

        dec wait
        beq +
        jmp prepare
+       lda #SPEED
        sta wait
        ldx #0                  ; everything one block to the left
-       !for R, 0, 6 {
          lda lit+R*20+1,x
          sta lit+R*20,x
        }
        inx
        cpx #19
        bne -
        ldy #0
        lda (text),y
        bpl +
        lda #<TEXT              ; end of the text
        sta text
        lda #>TEXT
        sta text+1
        lda (text),y
+       inc text
        bne +
        inc text+1
+       !for R, 0, 6 {          ; new column on the right
          ldy #0
          lsr
          bcc +
          ldy #4
+         sty lit+R*20+19
        }
prepare ldx #19
-       !for R, 0, 6 {
          lda glow+R*20,x
          ora lit+R*20,x
          tay
          lda next,y
          sta glow+R*20,x
          tay
          lda shade,y
          sta ready+R*20,x
        }
        dex
        bmi +
        jmp -
+       rts
next    !byte 0,0,1,2,3,3,3,3           ; dark: fade out, lit: full at once
shade   !byte $60,$66,$6b,$63           ; black, blue, grey, cyan blocks

; run the code of the next frame
play    ldy #0
        lda (ptr),y
        sta $de00
        iny
        lda (ptr),y
        sta call+1
        iny
        lda (ptr),y
        sta call+2
        iny
        lda (ptr),y
        sta callc+1
        iny
        lda (ptr),y
        sta callc+2
        lda #$07
        sta $de02
        lda #$37
        sta $01
call    jsr $8000               ; bitmap and sprites
        lda level               ; colours not while fading out
        bne +
callc   jsr $8000
+       lda #$35
        sta $01
        lda #$04
        sta $de02
        lda ptr
        clc
        adc #5
        sta ptr
        bcc +
        inc ptr+1
+       lda left
        bne +
        dec left+1
+       dec left
        lda left
        ora left+1
        bne +
        jmp rewind
+       rts

regadr  !byte 0,1,2,3,4,5,6,7,8,9,16
regs    !bin "build/grid_regs.bin"
colw    !byte 1,15,12,11,11,0   ; ball white, red, light red; shadow
colr    !byte 2,2,9,9,0,0
coll    !byte 10,8,2,9,0,0
cols    !byte 11,11,11,0,0,0
!align 255,0
fade                            ; grid colours per fade level
        !for C, 0, 15 { !byte C*16 }
        !byte $00,$30,$20,$e0,$60,$50,$60,$70,$80,$90,$a0,$b0,$c0,$d0,$40,$f0
        !byte $00,$e0,$20,$40,$60,$50,$b0,$70,$80,$90,$a0,$b0,$c0,$d0,$60,$f0
        !byte $00,$40,$90,$60,$b0,$b0,$b0,$70,$80,$90,$90,$b0,$b0,$b0,$b0,$b0
        !byte $00,$60,$00,$b0,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$b0,$00
        !fill 16, 0
base    !bin "build/grid_base.bin"
table   !bin "build/grid_tab.bin"
!if * > $4000 { !error "grid code runs into the graphics" }
