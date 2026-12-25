; ---------------------------------------------------------------
;  Part: LUNARJETMAN tech-tech through the open side borders (PAL)
;
;  The logo is 304 pixels wide and every raster line has its own position,
;  -18 to +36 pixels from the left screen edge in steps of 2:
;   $d018 picks one of 7 charsets (logo shifted by whole characters)
;   $d016 bits 0-2 shift by 0-6 pixels
;   $d016 bit 3 is cleared in cycle 56 of every line, which opens the side
;   borders. No characters there, so sprite 6 (left) and 7 (right) show the
;   overhang; their contents are redrawn every frame.
;
;  VIC bank $4000: screen, sprites at $4400, 7 charsets from $4800.
;  $8000: sprite overhang tables. Both are made by pack.py from logo/logo.png.
; ---------------------------------------------------------------
!cpu 6502
!source "api.inc"
!ifndef LSHOW { LSHOW = 8 }     ; x 64 frames, 0 = stay forever

wave1   = $02
wave2   = $03
p1      = $04
p2      = $05
z16     = $10                   ; copies for the lines after a badline
z18     = $18
dummy   = $0340
buf16   = $0400                 ; $d016 per line, 40 columns
bufx    = $0440                 ; same with 38 columns
buf18   = $0480                 ; $d018 per line
pos     = $04c0                 ; position 0-27
shown   = $0341                 ; fade level now in colour RAM
SPR     = $4400
TAB     = $8000
LROW    = 9
LTOP    = 127                   ; first raster line, a badline
SPRY    = LTOP-9
; Cycle tuning. Each has exactly one working value, recheck after any change
; between the interrupt and the first line.
!ifndef PADA { PADA = 44 }      ; places the writes of the inc at the sprite DMA
!ifndef PADB { PADB = 138 }     ; distance to the first line

!macro waste .n {               ; .n cycles, not 1
  !if .n & 1 {
    bit p1
    !fill (.n-3)/2, $ea
  } else {
    !fill .n/2, $ea
  }
}

* = PART
        jmp init
        jmp doframe
        jmp exit
        !byte LSHOW

init    lda #0
        sta wave1
        sta wave2
        sta $d017
        sta $d01b
        sta $d01d
        lda #$ff
        sta shown
        lda #$c0
        sta $d01c
        sta $d015
        lda #$80                ; x = 6 and 344
        sta $d010
        lda #6
        sta $d00c
        lda #<344
        sta $d00e
        rts

exit    lda #$c8
        sta $d016
        rts

doframe lda #$1f                ; 4 pixels down: vertically centred
        sta $d011
        lda #$d8
        sta $d016
        lda $dd00
        and #$fc
        ora #$02
        sta $dd00
        lda #SPRY
        sta $d00d
        sta $d00f
        lda #$10
        sta $43fe
        lda #$11
        sta $43ff
        jsr colours
        jsr waves
        jsr overhang
        lda #LTOP-4
        sta $d012
        lda #<irqlogo
        sta $fffe
        lda #>irqlogo
        sta $ffff
        rts

colours ldx level
        cpx shown
        beq +
        stx shown
        lda col1,x              ; bit pair 01
        sta $d022
        sta $d025
        lda col2,x              ; 10
        sta $d023
        sta $d02d
        sta $d02e
        lda col3,x              ; 11
        sta $d026
        ora #8
        ldx #119
-       sta $d800+LROW*40,x
        sta $d800+LROW*40+120,x
        dex
        bpl -
+       rts
col1    !byte 14,14,4,6,6,0
col2    !byte 6,6,6,6,0,0
col3    !byte 1,3,3,4,6,0

; two sines give each line its position
waves   inc wave1
        inc wave1
        inc wave2
        lda wave2
        sta p2
        lda wave1
        sta p1
        ldx #0
-       ldy p1
        lda sine1,y
        ldy p2
        clc
        adc sine2,y
        sta pos,x
        tay
        lda t16,y
        sta buf16,x
        and #$f7
        sta bufx,x
        lda t18,y
        sta buf18,x
        lda p1
        clc
        adc #1                  ; long curve: the logo slides more than it waves
        sta p1
        lda p2
        clc
        adc #3
        sta p2
        inx
        cpx #48
        bne -
        ; there is no time to change anything on a badline: repeat the line above
        !for L, 1, 5 {
          lda pos+L*8-1
          sta pos+L*8
          lda buf16+L*8-1
          sta buf16+L*8
        }
        !for L, 0, 5 {
          lda buf16+L*8+1
          sta z16+L
          lda buf18+L*8+1
          sta z18+L
        }
        rts

; draw what sticks out of the screen into the sprites
overhang
        !for L, 0, 47 {
          ldx pos+L
          !for B, 0, 5 {
            lda TAB+B*1536+L*32,x
            sta SPR+(L+8)/21*128+B/3*64+(L+8)%21*3+B%3
          }
        }
        rts

; ---------------------------------------------------------------
; CPU cycles per line: 1-3 and 11-63 (sprites 6 and 7 take 4-10), on
; badlines only 1-3, 11 and 55-63. Each block below starts in cycle 57 of
; the line before and ends with the write in cycle 56 that opens the border.
!align 255,0
irqlogo +waste PADA
        inc dummy               ; its writes run into the sprite DMA, which
        +waste PADB             ; removes the 0-2 cycles of jitter
        ldy buf18
        sty $d018
        ldx bufx
        lda buf16
        stx $d016
        !for L, 0, 47 {
          !if L % 8 = 0 {
            sta $d016
            +waste 5
          } else {
            !if L % 8 = 1 {
              lda z16+L/8
              sta $d016
              lda z18+L/8
              sta $d018
              !set F = 56-14-8
            } else {
              sta $d016
              sty $d018
              !set F = 56-8-8
            }
            !if L = 12 | L = 33 {       ; last line of a sprite row
              lda #$12+(L/33)*2
              sta $43fe
              lda #$13+(L/33)*2
              sta $43ff
              !set F = F-12
            }
            !if L = 4 | L = 20 {        ; place the next sprite row
              lda #SPRY+21+(L/20)*21
              sta $d00d
              sta $d00f
              !set F = F-10
            }
            !if L = 47 {
              +waste F
            } else {
              !if L % 8 = 7 {
                +waste F-4
              } else {
                +waste F-8
              }
            }
            ldx bufx+L
            !if L < 47 {
              lda buf16+L+1
              !if L % 8 < 7 { ldy buf18+L+1 }
            }
          }
          stx $d016
        }
        lda #$d8
        sta $d016
        jmp CORE+3

!align 255,0
sine1   !bin "build/lsine.bin"
sine2   = sine1+256
t16     !for I, 0, 27 { !byte $d8+(I*2 & 7) }
t18     !for I, 0, 27 { !byte (I/4+1)*2 }
!if * > $4000 { !error "logo code runs into the graphics" }
