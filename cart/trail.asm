; ---------------------------------------------------------------
;  Part: Trailblazer, a ball racing over a coloured track, 50 fps
;
;  The five lanes are multicolour characters in three colours (edge, middle,
;  centre). All three registers change on every raster line, taken from colour
;  tables indexed by position + depth of the line; that makes the tiles move.
;  A badline leaves no time, so it repeats the colours of the line above.
;
;  Sprites steal a varying number of cycles, so every line reads CIA timer A,
;  which runs in step with the raster, and waits for the rest (sync).
;
;  Camera steps are changed bytes as code in the cartridge. trail/design.py
;  has the track, the ball's run and the artwork, trail/build.py makes the
;  data, the colour loop (fill) and the raster code (kernel).
;
;  VIC bank $4000: screen, sky charset $4800, track $5000/$5800/$6000,
;  8 ball frames $6800, shadow $7000. $8000: colour tables, $9400: the lap.
; ---------------------------------------------------------------
!cpu 6502
!source "api.inc"
!ifndef TSHOW { TSHOW = 0 }     ; x 64 frames, 0 = stay forever
!ifndef PADT { PADT = 25 }      ; phase of the timer: when each line's writes start
COLS    = $8000                 ; [3 brightnesses][3 lanes][512]
LAPX    = $9400
LAPY    = $9800
LAPF    = $9c00                 ; distance, camera step * 4
MAP     = $a000                 ; colours of 256 tile rows per lane

pos     = $02
tile    = $03                   ; next tile row
cam     = $04
lap     = $05                   ; 16 bit frame of the lap
lp      = $07                   ; pointer
intro   = $09                   ; frames since the start, stops at 255
tmp     = $0a
todo    = $0b
cl      = $0c                   ; 9 colours of a tile row
bank    = $16
time    = $17
skydone = $18
dummy   = $19

* = PART
        jmp init
        jmp doframe
        rts
        nop
        nop
        !byte TSHOW

init    lda #0
        sta pos
        sta lap
        sta lap+1
        sta intro
        sta time
        sta skydone
        sta $d015
        sta $d017
        sta $d01b
        sta $d010
        sta $d02b               ; shadow
        lda #30
        sta tile
        lda #CAMMID
        sta cam
        lda #62                 ; timer A: 63 cycles, one raster line
        sta $dc04
        lda #0
        sta $dc05
        tax
        ldy #18
clear   sta COLS,x              ; no track yet: it comes in from far away
        inx
        bne clear
        inc clear+2
        dey
        bne clear
        lda #>COLS
        sta clear+2
        lda #0
-       sta $d800,x             ; sky appears later
        sta $d900,x
        inx
        bne -
        lda #8
-       sta $d800+400,x
        sta $d800+600,x
        sta $d800+750,x
        inx
        cpx #250
        bne -
        lda #$0f
        sta $d01c
        lda #$10
        sta $d01d
        lda #1
        ldx #3
-       sta $d027,x
        dex
        bpl -
        lda #2
        sta $d025
        lda #10
        sta $d026
        rts

doframe lda #0
        sta $d021
        ldx level
        lda sky1,x
        sta $d022
        lda sky2,x
        sta $d023
        lda #$02
        sta $d018
        lda #$d8
        sta $d016
        lda #$1b
        sta $d011
        lda $dd00
        and #$fc
        ora #$02
        sta $dd00
        inc time

        ; ---- ball
        lda lap
        sta lp
        lda lap+1
        ora #>LAPY
        sta lp+1
        ldy #0
        lda (lp),y
        sta tmp                 ; y
        lda lap+1
        ora #>LAPX
        sta lp+1
        lda (lp),y
        sta $d000
        sta $d004
        sta $d008
        clc
        adc #24
        sta $d002
        sta $d006
        ldx intro
        cpx #112
        bcs +
        cpx #96
        bcc ++
        lda tmp                 ; it drops in when the track arrives
        sec
        sbc drop-96,x
        sta tmp
+       lda #$1f
        sta $d015
++      lda tmp
        sta $d001
        sta $d003
        clc
        adc #21
        sta $d005
        sta $d007
        lda #202
        sta $d009
        lda time
        and #7
        asl
        asl
        ora #$a0
        ldx #0
-       sta $43f8,x
        clc
        adc #1
        inx
        cpx #4
        bne -

        ; ---- distance and camera
        lda lap+1
        ora #>LAPF
        sta lp+1
        lda (lp),y
        sta todo
        and #3
        clc
        adc pos
        tax
        eor pos
        stx pos
        and #$f8
        beq +
        jsr newtile
+       ldx cam
        lda todo
        and #12
        beq camdone
        cmp #4
        bne left
        inc cam
        lda upl,x
        ldy uph,x
        pha
        lda upb,x
        jmp docam
left    dec cam
        lda dnl,x
        ldy dnh,x
        pha
        lda dnb,x
docam   sta $de00
        pla
        sta call+1
        sty call+2
        lda #$07
        sta $de02
        lda #$37
        sta $01
call    jsr $8000
        lda #$35
        sta $01
        lda #$04
        sta $de02
camdone inc lap
        bne +
        inc lap+1
+       lda lap
        cmp #<NFRAMES
        bne +
        lda lap+1
        cmp #>NFRAMES
        bne +
        lda #0
        sta lap
        sta lap+1
+       ldx pos
        jsr fill

        ; ---- sky, stars
        lda level
        bne +
        lda skydone
        bne twinkle
        inc skydone
        ldx #199
-       lda skycol,x
        sta $d800,x
        lda skycol+200,x
        sta $d800+200,x
        dex
        cpx #$ff
        bne -
        beq +
twinkle lda time
        and #7
        tax
        lda starl,x
        sta lp
        lda starh,x
        sta lp+1
        lda time
        lsr
        lsr
        lsr
        and #7
        tax
        lda twcol,x
        ldy #0
        sta (lp),y
+
        lda intro
        cmp #255
        beq +
        inc intro
+       cmp #60                 ; set the timer while there are no sprites
        bcs +
        lda #126
        ldx #<irq0
        ldy #>irq0
        bne ++
+       lda #129
        ldx #<irqk
        ldy #>irqk
++      sta $d012
        stx $fffe
        sty $ffff
        rts
sky1    !byte 6,6,6,0,0,0
sky2    !byte 14,14,4,6,6,0
twcol   !byte 9,9,11,15,14,15,11,9

; colours of the next tile row, 8 units long, in three brightnesses
newtile ldx tile
        inc tile
        !for K, 0, 2 {
          lda MAP+K*256,x
          sta cl+K
          tay
          lda dim1,y
          sta cl+3+K
          lda dim2,y
          sta cl+6+K
        }
        txa
        asl
        asl
        asl
        tax
        lda #8
        sta tmp
-       !for K, 0, 8 {
          lda cl+K
          sta COLS+K*512,x
          sta COLS+K*512+256,x
        }
        inx
        dec tmp
        beq +
        jmp -
+       ldy #0
        rts

; ---- raster
irq0    lda #<irq1              ; as in fli.asm: removes the jitter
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
        nop
        lda $d012
        cmp $d012
        beq +
+       !if PADT & 1 { bit dummy }
        !fill PADT/2-(PADT&1), $ea
        lda #$11
        sta $dc0e
irqk    lda $d012
        cmp #130
        bne irqk
        clc
        jmp kernel

        !align 127,0
; returns at the same raster cycle, whenever it is called
sync    lda $dc04
        eor #$3f
        sta *+4
        bcc *+2
        !fill 62, $a9
        !byte $a5,$ea
        rts
!source "build/trail.inc"
!if * > $4000 { !error "code runs into the graphics by ", *-$4000 }
