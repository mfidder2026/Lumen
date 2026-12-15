// src/toplijst.asm — de vijf beste scores, elk met een naam van drie tekens
//
// tl_score: vijf scores van 3 bytes BCD (laag eerst), de beste eerst; tl_naam: de namen erbij, 3
// schermcodes per naam. Samen 30 bytes, zo ook in het bestand "LUMEN HI" (src/schijf.asm). `hi` (de HUD)
// is altijd de bovenste score. Na game over: hoger dan een van de vijf (gelijk telt niet) = een plek in
// de lijst; de speler kiest zijn naam met omhoog/omlaag en vuur, en het spel bewaart de lijst.

// Na game over: hoort score in de lijst? Dan schuiven de lagere een plek op, staat score op zijn plek
// (met de naam van de vorige keer), wordt hi bijgewerkt en is hinieuw 1. tl_x = 3 * plek.
top_plaats: {
        ldx #0
zoek:   lda score + 2
        cmp tl_score + 2, x
        bcc lager
        bne hoger
        lda score + 1
        cmp tl_score + 1, x
        bcc lager
        bne hoger
        lda score
        cmp tl_score, x
        beq lager
        bcs hoger
lager:  inx
        inx
        inx
        cpx #3 * TOP
        bne zoek
        rts
hoger:  stx tl_x
        ldy #3 * TOP - 4                   // de laatste byte van plek 4; plek 5 valt eraf
schuif: cpy tl_x
        bcc gedaan
        lda tl_score, y
        sta tl_score + 3, y
        lda tl_naam, y
        sta tl_naam + 3, y
        dey
        bpl schuif
gedaan: ldx tl_x
        lda score
        sta tl_score, x
        lda score + 1
        sta tl_score + 1, x
        lda score + 2
        sta tl_score + 2, x
        jsr naam_zet
        inc hinieuw
        // en hi is de bovenste
}
zet_hi: {
        ldx #2
lus:    lda tl_score, x
        sta hi, x
        dex
        bpl lus
        rts
}

// de gekozen tekens (tl_keus) als naam op plek tl_x
naam_zet: {
        ldy #0
        ldx tl_x
lus:    stx tl_i
        ldx tl_keus, y
        lda tekens, x
        ldx tl_i
        sta tl_naam, x
        inx
        iny
        cpy #3
        bne lus
        rts
}

// De naam kiezen voor plek tl_x. Bovenste HUD-regel: uitleg; onderste: de plek, de naam en de score.
// Omhoog/omlaag = een ander teken (vasthouden herhaalt), links = een teken terug, vuur = volgend teken;
// na het derde is de naam klaar. Ook klaar na RUN/STOP of 30 s zonder invoer.
naam_invoer: {
        ldx #39
uitleg: lda naamuitleg, x
        sta HUD, x
        dex
        bpl uitleg
        lda #0
        sta tl_pos
        sta tl_stil
        sta tl_stil + 1
lus:    jsr naam_zet
        jsr wis_rij
        ldx tl_x
        ldy #12
        jsr top_regel
        lda frame                          // het teken dat je kiest knippert
        and #$10
        beq toon
        lda #12 + 5                        // kolom van de naam (top_regel)
        clc
        adc tl_pos
        tax
        lda #$20
        sta HUD + 40, x
toon:   jsr wacht_beeld
        jsr lees_invoer
        inc tl_stil
        bne tijd
        inc tl_stil + 1
tijd:   lda tl_stil + 1
        cmp #>1500                         // 30 s niets gedaan: zo is het goed
        bcc nog
        lda tl_stil
        cmp #<1500
        bcs klaar
nog:    lda druktoets
        and #2                             // RUN/STOP
        bne klaar
        lda inv
        beq lus
        lda #0
        sta tl_stil
        sta tl_stil + 1
        lda druk
        and #$10
        bne vuur
        lda druk
        and #4
        bne terug
        lda inv
        and #3
        beq lus
        lda druk
        and #3
        bne stap                           // net ingedrukt: meteen
        dec tl_herh
        bne lus
        lda #5                             // vastgehouden: elke 5 beelden
        bne stap2
stap:   lda #18                            // en na 18 beelden de herhaling
stap2:  sta tl_herh
        ldx tl_pos
        lda inv
        and #1
        beq omlaag
        lda tl_keus, x                     // omhoog: het volgende teken
        clc
        adc #1
        cmp #AANTAL_TEKENS
        bcc zet
        lda #0
        beq zet
omlaag: lda tl_keus, x
        sec
        sbc #1
        bcs zet
        lda #AANTAL_TEKENS - 1
zet:    sta tl_keus, x
        lda #SFX_TIK
        jsr sfx
        jmp lus
terug:  lda tl_pos
        beq naar_lus
        dec tl_pos
naar_lus:
        jmp lus
vuur:   lda #SFX_KLIK
        jsr sfx
        inc tl_pos
        lda tl_pos
        cmp #3
        bne naar_lus
klaar:  lda #3
        sta tl_pos
        jsr naam_zet
        jsr wis_rij
        ldx tl_x
        ldy #12
        jmp top_regel
}

// de onderste HUD-regel leeg
wis_rij: {
        lda #$20
        ldx #39
lus:    sta HUD + 40, x
        dex
        bpl lus
        rts
}

// Plek X/3 van de lijst in de onderste HUD-regel vanaf kolom Y: "1ST  ABC  012340" (16 tekens).
top_regel: {
        stx tl_i
        lda #<[HUD + 40]
        sta zp_dst
        lda #>[HUD + 40]
        sta zp_dst + 1
        lda #3
        sta tl_n
rang:   lda rangtekst, x
        sta (zp_dst), y
        inx
        iny
        dec tl_n
        bne rang
        iny
        iny
        ldx tl_i
        lda #3
        sta tl_n
naam:   lda tl_naam, x
        sta (zp_dst), y
        inx
        iny
        dec tl_n
        bne naam
        iny
        iny
        ldx tl_i
        lda tl_score + 2, x
        jsr bcd_uit
        lda tl_score + 1, x
        jsr bcd_uit
        lda tl_score, x
        jmp bcd_uit
}

// Titel: pagina A (0-2) van de lijst in de onderste HUD-regel; twee plekken per pagina, de vijfde alleen.
top_pagina: {
        sta tl_n
        jsr wis_rij
        lda tl_n
        cmp #2
        beq vijfde
        asl                                // 6 * pagina
        adc tl_n
        asl
        pha
        tax
        ldy #1
        jsr top_regel
        pla
        clc
        adc #3
        tax
        ldy #23
        jmp top_regel
vijfde: ldx #12
        ldy #12
        jmp top_regel
}

rangtekst: .text "1ST2ND3RD4TH5TH"
.errorif * - rangtekst != 3 * TOP, "een rang per plek"
naamuitleg: Midden("TOP FIVE! UP/DOWN, FIRE: YOUR NAME")
// de tekens voor een naam: A-Z, punt, streep, spatie
tekens: .text "ABCDEFGHIJKLMNOPQRSTUVWXYZ.- "
.label AANTAL_TEKENS = * - tekens

toplijst:
tl_score: .fill 3 * TOP, 0
tl_naam:  .fill 3 * TOP, $2e               // "..."
.errorif * - toplijst != 6 * TOP, "toplijst: 30 bytes, zo ook in LUMEN HI"
tl_keus: .byte 0, 0, 0                     // de laatst gekozen naam (index in tekens), voor de volgende keer
tl_x:    .byte 0                           // 3 * plek in de lijst
tl_pos:  .byte 0                           // welk teken van de naam (0-2)
tl_i:    .byte 0
tl_n:    .byte 0
tl_herh: .byte 0
tl_stil: .word 0
