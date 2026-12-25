; Start of a single part .prg: move core and $c000 data into place
!cpu 6502
!to "build/stub.bin", plain
* = $0801
        !word nl, 2026
        !byte $9e
        !text "2064"
        !byte 0
nl      !word 0
* = $0810
        sei
        ldx #0
-       lda mover,x
        sta $0400,x
        inx
        bne -
        jmp $0400
mover
!pseudopc $0400 {
        lda #$34
        sta $01
        ldy #$3c                ; $8000-$bbff -> $c000
        ldx #0
m1      lda $8000,x
m2      sta $c000,x
        inx
        bne m1
        inc m1+2
        inc m2+2
        dey
        bne m1
-       !for P, 0, 3 {
          lda $bc00+P*256,x
          sta $0800+P*256,x
        }
        inx
        bne -
        lda #$35
        sta $01
        jmp $0800
}
