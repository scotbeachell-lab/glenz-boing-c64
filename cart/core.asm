; ---------------------------------------------------------------
;  Resident core: plays the music every frame, fades and sequences the
;  parts, loads them from EasyFlash. The music keeps playing while loading.
;
;  A part is a set of page aligned blocks. Its code sits at $2800:
;   init  - main program, interrupts on, screen off
;   frame - once per frame from raster line 251. Must set up its display,
;           use "level" for its colours, and either leave the raster
;           interrupt alone or start its own chain ending in jmp CORE+3
;   exit  - clean up (from the interrupt)
; ---------------------------------------------------------------
!cpu 6502
!source "api.inc"
FADE    = 6
phase   = $e1           ; 0 fade in, 1 show, 2 fade out
tick    = $e2
count   = $e3
active  = $e4
part    = $e5
bank    = $e6
blk     = $e8           ; pointer into block list
tune    = $ea           ; current tune
playing = $eb
volume  = $ec           ; 15 = full
fading  = $ed           ; frames to the next volume step, 0 = not fading
VOLREG  = $ee           ; tunes write here instead of $d418, see pack.py
tick2   = $ef
MFADE   = 10            ; frames per step, 15 steps

* = CORE
        jmp cold
endirq  lda #1                  ; +3: back to the core for the next frame
        sta $d019
        jsr arm
        rti

cold    sei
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
        sta $d020
        sta $d021
        sta active
        ldx #$18
-       sta $d400,x
        dex
        bpl -
        lda #<irqk              ; interrupts arrive here when the KERNAL
        sta $0314               ; is visible (reading the cartridge) ...
        lda #>irqk
        sta $0315
        lda #<nmi
        sta $0318
        sta $fffa
        lda #>nmi
        sta $0319
        sta $fffb
        jsr arm                 ; ... and through $fffe otherwise
        lda $dd02
        ora #3
        sta $dd02
        lda #$35
        sta $01
        lda #0
        sta playing
        sta fading
        sta VOLREG
        lda #$ff
        sta part
        sta tune
        lda #1
        sta $d01a
        sta $d019
        cli

nextpart
        lda #<idle
        sta idle+1
        lda #>idle
        sta idle+2
        ldx part
        inx
        cpx #NPARTS
        bcc +
        ldx #0
+       stx part
        lda parttune,x
        cmp tune
        beq +                   ; same tune: just keeps playing
        sta tune
        jsr stopmusic
!if CART {
        ldx tune
        lda tunelo,x
        ldy tunehi,x
        tax
        jsr load
}
+
!if CART {
        ldx part
        lda partlo,x
        ldy parthi,x
        tax
        jsr load
}
        jsr PART
        lda #5
        sta level
        lda #0
        sta phase
        sta tick
        lda playing
        bne +
        ldx #7                  ; some players expect clean zero page
        lda #0
-       sta $f8,x
        dex
        bpl -
        tax
        tay
        jsr MUSIC
        inc playing
+       inc active
idle    jmp idle                ; parts rely on this: 0-2 cycles IRQ jitter.
                                ; The interrupt redirects it to nextpart
nmi     rti

; ---------------------------------------------------------------
irq     pha
        txa
        pha
        tya
        pha
irqk    lda $01
        pha
        lda #$35
        sta $01
        lda #1
        sta $d019
        lda playing             ; music first, so it never waits for a part
        beq +
        jsr MUSIC+3
        jsr setvolume
+
        lda active
        beq +
        jsr PART+3
        jsr timing
+       pla
        sta $01
        pla
        tay
        pla
        tax
        pla
        rti

; volume = the tune's own, limited to our fade
setvolume
        lda fading
        beq +
        dec fading
        bne +
        lda #MFADE
        sta fading
        lda volume
        beq +
        dec volume
+       lda VOLREG
        and #15
        cmp volume
        bcc +
        lda volume
+       sta tick2
        lda VOLREG
        and #$f0
        ora tick2
        sta $d418
        rts

stopmusic
        lda #0
        sta playing
        sta fading
        ldx #$18
-       sta $d400,x
        dex
        bpl -
        lda #15
        sta volume
        rts

arm     lda #251
        sta $d012
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        rts

; ---------------------------------------------------------------
timing  inc tick
        lda phase
        cmp #1
        beq hold
        lda tick
        cmp #FADE
        bcc tdone
        lda #0
        sta tick
        lda phase
        bne out
        dec level
        bne tdone
        lda PART+9
        sta count
        inc phase
tdone   rts
hold    lda PART+9              ; 0 = never ends
        beq tdone
        lda count               ; 128 frames left: fade the music out, too,
        cmp #3                  ; if the next part has another tune
        bcs +
        lda fading
        bne +
        ldx part
        inx
        cpx #NPARTS
        bcc ++
        ldx #0
++      lda parttune,x
        cmp tune
        beq +
        lda #MFADE
        sta fading
+       lda tick
        and #63
        bne tdone
        dec count
        bne tdone
        sta tick
        inc phase
        rts
out     inc level
        lda level
        cmp #5
        bcc tdone
        jsr PART+6
        lda #0
        sta active
        sta $d015
        lda #$0b                ; screen off
        sta $d011
        lda #<nextpart
        sta idle+1
        lda #>nextpart
        sta idle+2
        jmp arm

; ---------------------------------------------------------------
; Load a block list (x/y = address) and unpack it, see lz.py. Entries: bank,
; source page ($80-$bf), target page. Target page 0 ends the list.
; Unpacks with $01=$34, RAM everywhere, from a page buffer at $0700.
!if CART {
dst     = $80                   ; parts leave $80-$df alone
from    = $82
len     = $84
tok     = $85
get1    = $86

!macro get {                    ; next byte -> A, keeps X, Y = 0
        ldy get1
        lda $0700,y
        inc get1
        bne +
        jsr refill
+       ldy #0
}
load    stx blk
        sty blk+1
nextblk lda #$35
        sta $01
        ldy #0
        sty dst
        sty get1
        lda (blk),y
        sta bank
        iny
        lda (blk),y
        sta rd+2
        iny
        lda (blk),y
        bne +
        rts
+       sta dst+1
        jsr refill
token   +get
        tax
        beq blkend
        bmi match
lits    +get
        sta (dst),y
        inc dst
        bne +
        inc dst+1
+       dex
        bne lits
        beq token
match   stx tok
        and #$3f
        clc
        adc #2
        sta len
        +get
        tax                     ; offset, low byte
        bit tok
        bvs short
        +get
        jmp far
short   txa
        bne +
        lda #1                  ; 0 = 256
        bne far
+       lda #0
far     sta tok                 ; high byte
        stx from
        lda dst
        sec
        sbc from
        sta from
        lda dst+1
        sbc tok
        sta from+1
-       lda (from),y
        sta (dst),y
        iny
        cpy len
        bne -
        tya
        clc
        adc dst
        sta dst
        bcc +
        inc dst+1
+       jmp token
blkend  lda blk
        clc
        adc #3
        sta blk
        bcc +
        inc blk+1
+       jmp nextblk

refill  pha                     ; next page of the cartridge -> buffer
        lda #$37
        sta $01
        lda bank
        sta $de00
        lda #$07                ; 16K mode
        sta $de02
        ldy #0
rd      lda $8000,y
        sta $0700,y
        iny
        bne rd
        lda #$04                ; cartridge off
        sta $de02
        inc rd+2
        lda rd+2
        cmp #$c0
        bne +
        lda #$80
        sta rd+2
        inc bank
+       lda #$34
        sta $01
        pla
        rts
}
!source "build/dir.inc"
