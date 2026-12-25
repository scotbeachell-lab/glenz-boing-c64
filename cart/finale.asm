; ---------------------------------------------------------------
;  Part: greetings and credits over a 3D starfield, 50 fps
;
;  The text (credits.txt) scrolls up one pixel per frame. While one screen
;  shows, the other gets the text one character row further on.
;  A star is one of 128 characters with a dot in one place. It is only drawn where
;  the screen is empty, so it passes behind the letters. The paths are
;  tables from finale/build.py.
;
;  Each frame: apply erases and draws all stars before the screen begins,
;  then compute puts the next positions into the code of apply.
;
;  VIC bank $4000: screens $4000/$4400, charset $4800, text $5000.
;  $8000 column, $9800 line, $b000 pixel + colour of every star and step.
; ---------------------------------------------------------------
!cpu 6502
!source "api.inc"
!source "build/finale.inc"      ; STARS, ROWS
!ifndef ESHOW { ESHOW = 0 }     ; x 64 frames, 0 = stay forever
MAP     = $5000
TCOL    = $8000
TLINE   = $9800
TPIX    = $b000
ulo     = $c800                 ; tables by line: screen offset, character, text colour
uhi     = $c900
ubit    = $ca00
ucol    = $cb00
xbit    = $cc00
xcol    = $cc80
NONE    = $cf                   ; page to erase in when there was no star

step    = $02
offs    = $03                   ; lines scrolled, 0-7
buf     = $04                   ; high byte of the visible screen
top     = $05
src     = $06                   ; next text row for the hidden screen
dst     = $08
next    = $0a                   ; first text row of the next screen
rows    = $0c
colour  = $10                   ; text colour under every star

* = PART
        jmp init
        jmp doframe
        rts
        nop
        nop
        !byte ESHOW

init    lda #0
        sta step
        sta offs
        sta top
        lda #$40
        sta buf
        lda #<(MAP+40)
        sta next
        lda #>(MAP+40)
        sta next+1
        jsr restart
        lda #<$d800
        sta dst
        lda #>$d800
        sta dst+1
        ldx #0                  ; every row has its colour
--      lda rowc,x
        ldy #39
-       sta (dst),y
        dey
        bpl -
        lda dst
        clc
        adc #40
        sta dst
        bcc +
        inc dst+1
+       inx
        cpx #25
        bne --
        lda #$44
        sta dst+1
        jsr restart
        jmp compute

doframe lda #7
        sec
        sbc offs
        ora #$10                ; 24 rows: hides the rows moving in and out
        sta $d011
        lda #$c8
        sta $d016
        lda buf
        and #4
        asl
        asl
        ora #2
        sta $d018
        lda $dd00
        and #$fc
        ora #$02
        sta $dd00
        lda #0
        sta $d015
        sta $d021
        jsr apply
        jsr hidden

        lda step
        clc
        adc #1
        and #127
        sta step
        inc offs
        lda offs
        cmp #8
        bne ++
        lda #0
        sta offs
        lda buf
        eor #4
        sta buf
        lda next
        clc
        adc #40
        sta next
        bcc +
        inc next+1
+       inc top
        lda top
        cmp #ROWS
        bne +
        lda #0
        sta top
        lda #<(MAP+40)
        sta next
        lda #>(MAP+40)
        sta next+1
+       jsr restart
++      jmp compute

restart lda next                ; begin with the hidden screen
        sta src
        lda next+1
        sta src+1
        lda #0
        sta dst
        lda buf
        eor #4
        sta dst+1
        lda #25
        sta rows
        rts

; four more rows of the hidden screen
hidden  ldx #4
--      lda rows
        beq +++
        dec rows
        ldy #39
-       lda (src),y
        sta (dst),y
        dey
        bpl -
        lda src
        clc
        adc #40
        sta src
        bcc +
        inc src+1
+       lda dst
        clc
        adc #40
        sta dst
        bcc +
        inc dst+1
+       dex
        bne --
+++     rts

APPLY   = 54                    ; bytes per star
apply   !for I, 0, STARS-1 {
          !set P = apply+I*APPLY
          lda #0
          sta NONE*256          ; +2 erase: +3 low, +4 high
          lda #6                ; +5: +6 text colour of the row
          sta NONE*256          ; +7: +8 low, +9 high
          lda #NONE
          sta P+4
          sta P+9
          lda NONE*256          ; +18: +19, +20 new place
          bne *+33
          lda #0                ; +23: +24 character
          sta NONE*256          ; +25: +26, +27
          lda #0                ; +28: +29 colour
          sta NONE*256          ; +30: +31, +32
          lda P+19              ; remember for the next frame
          sta P+3
          sta P+8
          lda P+20
          sta P+4
          lda P+32
          sta P+9
        }
        rts

compute ldy step
        !for I, 0, STARS-1 {
          !set P = apply+I*APPLY
          lda colour+I          ; of the star now on screen
          sta P+6
          lda TLINE+I*128,y
          clc
          adc offs
          tax
          lda ulo,x
          adc TCOL+I*128,y
          sta P+19
          sta P+26
          sta P+31
          lda uhi,x
          adc buf
          sta P+20
          sta P+27
          and #3
          ora #$d8
          sta P+32
          lda ucol,x
          sta colour+I
          lda ubit,x
          ldx TPIX+I*128,y
          ora xbit,x
          sta P+24
          lda xcol,x
          sta P+29
        }
        rts
!source "build/finale_rowc.inc"
!if * > $4000 { !error "code runs into the graphics by ", *-$4000 }
!if apply+STARS*APPLY != compute-1 { !error "APPLY should be ", (compute-1-apply)/STARS }
