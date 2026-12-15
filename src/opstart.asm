// src/opstart.asm — het laadscherm: het eerste bestand op de diskette ("LUMEN")
//
// LOAD"*",8,1 (of "Run" op een C64 Ultimate) laadt eerst dit kleine programma. Het zet meteen een
// scherm neer: het logo, een voortgangsbalk en een statusregel. Daarna laadt het het spel ("LUMEN GAME")
// met de KERNAL, byte voor byte, en vult de balk per blok; het vakje aan de kop van de balk knippert zolang
// er bytes binnenkomen. Het spel zelf zet daarna in de statusregel wat het bij het opstarten doet
// (de drive klaarzetten, de scores lezen), zodat je ook dan ziet waar het is.
//
// Het scherm staat al waar het spel het zelf gebruikt: VIC-bank 3, tekst op SCHERM ($c000), het eigen
// font omgekeerd op TEKENS ($c800). Daardoor verandert er niets als het spel het overneemt. Omgekeerd
// font: de letter is $d021 (LS_TEKST), de rest van het vakje de kleur uit het kleur-RAM. Een spatie is
// dus een vol blok in de kleur van het kleur-RAM: daar zijn het logo en de balk van gemaakt.

.const K_SETLFS = $ffba
.const K_SETNAM = $ffbd
.const K_OPEN   = $ffc0
.const K_CLOSE  = $ffc3
.const K_CHKIN  = $ffc6
.const K_CLRCHN = $ffcc
.const K_CHRIN  = $ffcf
.const K_READST = $ffb7

.const LS_TEKST  = 15                      // lichtgrijs: alle letters op het laadscherm
.const LS_LEEG   = 12                      // middengrijs: de lege balk
.const LS_VOL    = GEEL                    // de gevulde balk
.const LS_SCHAD  = 11                      // donkergrijs: de schaduw van het logo
.const LS_BALKRIJ = 16
.const LS_BALKKOL = 4
.const LS_BALK   = 32                      // vakjes
.const LS_STATUSRIJ = 18
.const LS_STATUS = SCHERM + LS_STATUSRIJ * 40 + 12   // 16 tekens, ook voor het spel (toon_status)
.const LS_LADER  = $7000                   // de lader draait in de laadbuffer: het spel komt op $0801

.label ls_dst = $fb                        // zeropage die de KERNAL vrijlaat
.label ls_src = $fd

// de stap per blok van het spel (met het laadadres) in 1/256 vakje
.label LS_STAP = floor(LS_BALK * 256 / ceil([programma_eind - $0801 + 2] / 254))

// ---- het scherm, gemaakt door Kick Assembler: logo met schaduw, tekst, de lege balk -------------
.var ls_logo = List().add(
        "##.....##..##.##...##.######.##...##",
        "##.....##..##.###.###.##.....###..##",
        "##.....##..##.##.#.##.##.....##.#.##",
        "##.....##..##.##...##.#####..##..###",
        "##.....##..##.##...##.##.....##...##",
        "##.....##..##.##...##.##.....##...##",
        "######..####..##...##.######.##...##")
.var ls_logokleur = List().add(WIT, GEEL, GEEL, GEEL, ORANJE, ORANJE, BRUIN)
.const LS_LOGORIJ = 2
.const LS_LOGOKOL = 2

.var ls_scherm = List()
.var ls_kleur = List()
.for (var i = 0; i < 1000; i++) {
        .eval ls_scherm.add($20)
        .eval ls_kleur.add(ZWART)
}
.for (var r = 0; r < ls_logo.size(); r++) {
        .for (var k = 0; k < ls_logo.get(r).size(); k++) {
                .if (ls_logo.get(r).charAt(k) == '#') {
                        .var p = [LS_LOGORIJ + r] * 40 + LS_LOGOKOL + k
                        .eval ls_kleur.set(p, ls_logokleur.get(r))
                        // schaduw rechtsonder, alleen waar geen logo staat
                        .var s = p + 41
                        .var sr = r + 1
                        .var sk = k + 1
                        .var leeg = sr >= ls_logo.size() || sk >= ls_logo.get(r).size()
                        .if (!leeg) .eval leeg = ls_logo.get(sr).charAt(sk) != '#'
                        .if (leeg) .eval ls_kleur.set(s, LS_SCHAD)
                }
        }
}
// tekst: schermcodes (het font is $00-$3f; een spatie blijft $20)
.function ls_code(c) {
        .if (c >= 'a' && c <= 'z') .return c - 'a' + 1
        .if (c >= 'A' && c <= 'Z') .return c - 'A' + 1
        .if (c == '@') .return 0
        .return c
}
.macro LsTekst(rij, tekst) {
        .var kol = floor([40 - tekst.size()] / 2)
        .for (var i = 0; i < tekst.size(); i++) {
                .eval ls_scherm.set(rij * 40 + kol + i, ls_code(tekst.charAt(i)))
        }
}
LsTekst(12, "CUT INTO THE DARK, CLAIM THE LIGHT")
LsTekst(LS_STATUSRIJ, "LOADING THE GAME")
LsTekst(22, "JOYSTICK IN PORT 2")
.for (var i = 0; i < LS_BALK; i++) {
        .eval ls_kleur.set(LS_BALKRIJ * 40 + LS_BALKKOL + i, LS_LEEG)
}

// paren (aantal, waarde), aantal 0 = einde
.function ls_rle(lijst) {
        .var uit = List()
        .var i = 0
        .while (i < lijst.size()) {
                .var n = 1
                .while (i + n < lijst.size() && n < 255 && lijst.get(i + n) == lijst.get(i)) .eval n++
                .eval uit.add(n, lijst.get(i))
                .eval i = i + n
        }
        .eval uit.add(0)
        .return uit
}

.segmentdef Opstart [start=$0801]
.segment Opstart

        .word ls_regel2, 10                // 10 SYS2061
        .byte $9e
        .text "2061"
        .byte 0
ls_regel2:
        .word 0
.errorif ls_begin != 2061, "SYS-adres klopt niet"

ls_begin: {
        lda #$0b                           // beeld uit zolang het scherm wordt opgebouwd
        sta $d011
        lda #ZWART
        sta $d020
        lda #LS_TEKST
        sta $d021
        ldx #0                             // het font (al omgekeerd) naar TEKENS
font:   lda ls_font, x
        sta TEKENS, x
        lda ls_font + $100, x
        sta TEKENS + $100, x
        inx
        bne font
        ldx #0                             // de lader naar LS_LADER (hooguit twee pagina's)
lader:  lda ls_laderbron, x
        sta LS_LADER, x
        lda ls_laderbron + $100, x
        sta LS_LADER + $100, x
        inx
        bne lader
        lda #<ls_schermdata
        ldx #>ls_schermdata
        ldy #>SCHERM
        jsr ls_uitpak
        lda #<ls_kleurdata
        ldx #>ls_kleurdata
        ldy #>KLEURRAM
        jsr ls_uitpak
        lda $dd02                          // VIC-bank 3, zoals het spel
        ora #%00000011
        sta $dd02
        lda $dd00
        and #%11111100
        ora #toVicBank(SCHERM)
        sta $dd00
        lda #D018_TEKST
        sta $d018
        lda #$08
        sta $d016
        lda #$1b
        sta $d011
        jmp ls_laden
}

// A/X = de paren, Y = hoge byte van het doel (lage byte 0)
ls_uitpak: {
        sta ls_src
        stx ls_src + 1
        sty ls_dst + 1
        ldy #0
        sty ls_dst
paar:   lda (ls_src), y
        beq klaar
        tax
        inc ls_src
        bne !+
        inc ls_src + 1
!:      lda (ls_src), y
        inc ls_src
        bne vul
        inc ls_src + 1
vul:    sta (ls_dst), y
        inc ls_dst
        bne !+
        inc ls_dst + 1
!:      dex
        bne vul
        beq paar
klaar:  rts
}

ls_font:
        .var ls_f = LoadBinary("data/lumen/font.bin")
        .fill ls_f.getSize(), ls_f.get(i) ^ $ff
ls_schermdata:
        .var ls_sp = ls_rle(ls_scherm)
        .fill ls_sp.size(), ls_sp.get(i)
ls_kleurdata:
        .var ls_kp = ls_rle(ls_kleur)
        .fill ls_kp.size(), ls_kp.get(i)

// ---- de lader: draait op LS_LADER ---------------------------------------------------------------
ls_laderbron:
.pseudopc LS_LADER {
ls_laden: {
        ldx $ba                            // het apparaat waar dit vandaan kwam, anders 8
        cpx #8
        bcs apparaat
        ldx #8
apparaat:
        lda #2
        ldy #0                             // secundair adres 0: de 1541 opent het als PRG
        jsr K_SETLFS
        lda #ls_naam_eind - ls_naam
        ldx #<ls_naam
        ldy #>ls_naam
        jsr K_SETNAM
        jsr K_OPEN
        bcs fout
        ldx #2
        jsr K_CHKIN
        bcs fout
        jsr K_CHRIN                          // het laadadres: we laden altijd op $0801
        jsr K_READST
        bne fout                           // niet gevonden, of geen apparaat
        jsr K_CHRIN
        lda #<$0801
        sta ls_dst
        lda #>$0801
        sta ls_dst + 1
        lda #254 - 2                       // de bytes tot het eind van het eerste blok
        sta tel
byte:   jsr K_CHRIN
        ldy #0
        sta (ls_dst), y
        inc ls_dst
        bne !+
        inc ls_dst + 1
!:      dec tel
        bne kop
        lda #254
        sta tel
        clc
        lda acc
        adc #<LS_STAP
        sta acc
        lda acc + 1
        adc #>LS_STAP
        sta acc + 1
        jsr ls_vul
kop:    lda tel                            // het vakje aan de kop knippert: er komen bytes binnen
        lsr
        lsr
        lsr
        lsr
        lsr
        tax
        lda puls, x
        ldx acc + 1
        cpx #LS_BALK
        bcs st
        sta KLEURRAM + LS_BALKRIJ * 40 + LS_BALKKOL, x
st:     jsr K_READST
        beq byte
        and #%10000011                     // een fout midden in het bestand
        bne fout
        jsr K_CLRCHN
        lda #2
        jsr K_CLOSE
        lda #LS_BALK                       // de balk helemaal vol
        sta acc + 1
        jsr ls_vul
        jmp start.na_laadscherm
fout:   jsr K_CLRCHN
        lda #2
        jsr K_CLOSE
        ldx #15
!:      lda fouttekst, x
        sta LS_STATUS, x
        dex
        bpl !-
        lda #ROOD
        sta $d020
        jmp *
}

// de balk vullen tot acc + 1 vakjes
ls_vul: {
        ldx gevuld
lus:    cpx acc + 1
        bcs klaar
        cpx #LS_BALK
        bcs klaar
        lda #LS_VOL
        sta KLEURRAM + LS_BALKRIJ * 40 + LS_BALKKOL, x
        inx
        bne lus
klaar:  stx gevuld
        rts
}

.encoding "petscii_upper"
ls_naam:  .text "LUMEN GAME"
ls_naam_eind:
.encoding "screencode_upper"
fouttekst: .text "   LOAD ERROR   "
puls:     .byte WIT, GEEL, ORANJE, ROZE, ROOD, ROZE, ORANJE, GEEL
tel:      .byte 0
acc:      .word 0
gevuld:   .byte 0
}
.errorif * - ls_laderbron > $200, "de lader past niet in twee pagina's"

.segment Default
