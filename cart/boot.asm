; EasyFlash start: the machine resets in Ultimax mode with bank 0 at $e000
!cpu 6502
!to "build/boot.bin", plain
* = $ff00
        sei
        ldx #$ff
        txs
        cld
        lda #8
        sta $d016
        ldx #0
-       lda ram,x               ; only $0000-$0fff is RAM right now
        sta $0400,x
        inx
        cpx #ramend-ram
        bne -
        jmp $0400
ram
!pseudopc $0400 {
        lda #$37
        sta $01
        lda #$2f
        sta $00
        lda #0
        sta $de00
        lda #$07                ; 16K mode: bank 0 at $8000-$bfff
        sta $de02
        ldx #0
-       !for P, 0, 3 {
          lda $8000+P*256,x
          sta $0800+P*256,x
        }
        inx
        bne -
        jmp $0800
}
ramend
        !fill $fffa-*, $ff
        !word $ff00, $ff00, $ff00
