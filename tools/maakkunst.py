#!/usr/bin/env python3
"""maakkunst.py — alle beelden en sprites van LUMEN, zelf gemaakt en omgezet naar C64-data.

Niets komt uit een bestaand spel. De beelden zijn eigen 3D-scènes (tools/beelden.py, gerenderd met
tools/render3d.py) die tools/c64omzet.py (schilder_omzetten) omzet zoals een C64-tekenaar dat zou doen:
per gebied een 'ladder' van verwante C64-kleuren, vlakke banden met alleen op de overgang een raster,
geen losse spikkels, sterren en lampjes als bewuste punten, donkere randen om voorgrondvormen, en per
vakje van 4x8 beeldpunten zwart + drie eigen kleuren.

Schermmodel van de engine (zie docs/LUMEN.md):
  multicolor bitmap, 23 tekenrijen = 184 lijnen speelveld
  %00 = $d021 = zwart    (onontgonnen gebied: het donker)
  %01 = schermbyte hoog  (kleur 1 van het vakje)
  %10 = schermbyte laag  (kleur 2 van het vakje)
  %11 = kleur-RAM        (kleur 3; de engine maakt die wit zolang de snijlijn door het vakje loopt)

Uitvoer:
  data/lumen/titel.lz      titelbeeld: drie LZ-stromen achter elkaar (bitmap 7360, scherm 920, kleur 920)
  data/lumen/l1.prg .. l12.prg  de levels voor de schijf: laadadres $5000 + dezelfde drie stromen + het monster
                           van dat level (vierde stroom: 2 spriteblokken, zie MONSTERS)
  data/lumen/sprites.bin   12 spriteblokken van 64 bytes
  data/lumen/monsterkleur.bin  de kleuren van de monsters: 3 tabellen van 12 (eigen kleur, $d025, $d026)
  data/lumen/font.bin      het eigen font, schermcodes $00-$3f (tools/lettertype.py)
  build/lumen/beeldNN.png  hoe het op de C64 staat (2x vergroot); bronNN.png = de render ervoor
  build/lumen/overzicht.png

Gebruik:  python3 tools/maakkunst.py            alles (ongeveer een minuut)
          python3 tools/maakkunst.py kust molen  alleen deze scènes opnieuw (de rest blijft staan)
          python3 tools/maakkunst.py sprites     alleen sprites, monsters en font
"""
import math
import sys
import time
import warnings
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import c64beeld as cb  # noqa: E402  (palet + Lab-afstanden)
import beelden  # noqa: E402
import c64omzet  # noqa: E402
import lettertype  # noqa: E402

W, H = 320, 184           # speelveld in hires-beeldpunten
MW = W // 2               # multicolor-breedte
UIT = ROOT / "data" / "lumen"
VOORBEELD = ROOT / "build" / "lumen"
LAADBUF = 0x5000          # = LAADBUF in src/kaart.asm
LAADMAX = 0x7a00 - LAADBUF

ZWART, WIT, ROOD, CYAAN, PAARS, GROEN, BLAUW, GEEL = range(8)
ORANJE, BRUIN, ROZE, DGRIJS, GRIJS, LGROEN, LBLAUW, LGRIJS = range(8, 16)

# volgorde = beeldnummer: 0 = titel, 1..12 = level 1..12
VOLGORDE = ["titel", "kust", "molen", "onderwater", "nachtstad", "canyon", "bergmeer", "vulkaan", "planeet",
            "noorderlicht", "kasteel", "waterval", "ballonnen"]

# ---------------------------------------------------------------- compressie
def lz(data):
    """Eigen LZ-variant (decoder: lz_uitpak in src/scherm.asm).
    tokenbyte t: 0 = einde; 1..127 = zoveel letterlijke bytes volgen;
    128..255 = kopie van (t-128)+3 bytes van 'afstand' terug, afstand volgt als 2 bytes (laag, hoog)."""
    out = bytearray()
    lits = bytearray()
    tabel = {}
    n = len(data)
    i = 0

    def spoel():
        nonlocal lits
        while lits:
            stuk = lits[:127]
            out.append(len(stuk))
            out.extend(stuk)
            lits = lits[127:]

    def registreer(p):
        if p + 3 <= n:
            tabel.setdefault(data[p:p + 3], []).append(p)

    while i < n:
        beste, afst = 0, 0
        if i + 3 <= n:
            for j in reversed(tabel.get(data[i:i + 3], [])[-200:]):
                l = 3
                while i + l < n and l < 130 and data[j + l] == data[i + l]:
                    l += 1
                if l > beste:
                    beste, afst = l, i - j
                    if l == 130:
                        break
        if beste >= 4 or (beste == 3 and not lits):
            spoel()
            out.append(128 + beste - 3)
            out.extend(afst.to_bytes(2, "little"))
            for k in range(i, i + beste):
                registreer(k)
            i += beste
        else:
            lits.append(data[i])
            registreer(i)
            i += 1
            if len(lits) == 127:
                spoel()
    spoel()
    out.append(0)
    return bytes(out)


def unlz(comp):
    out = bytearray()
    i = 0
    while comp[i]:
        t = comp[i]
        i += 1
        if t < 128:
            out.extend(comp[i:i + t])
            i += t
        else:
            l = t - 128 + 3
            afst = comp[i] | comp[i + 1] << 8
            i += 2
            for _ in range(l):
                out.append(out[-afst])
    return bytes(out)


# ---------------------------------------------------------------- sprites
def hires_sprite(rijen):
    """rijen: strings met X en ., max 24 breed, max 21 hoog -> 64 bytes"""
    b = bytearray(64)
    for r, rij in enumerate(rijen):
        for c, ch in enumerate(rij):
            if ch == "X":
                b[r * 3 + c // 8] |= 0x80 >> (c % 8)
    return bytes(b)


def mc_sprite(rijen):
    """rijen: 12 tekens per rij; . = doorzichtig, a = $d025, b = eigen kleur, c = $d026"""
    code = {".": 0, "a": 1, "b": 2, "c": 3}
    b = bytearray(64)
    for r, rij in enumerate(rijen):
        for c, ch in enumerate(rij):
            b[r * 3 + c // 4] |= code[ch] << (6 - 2 * (c % 4))
    return bytes(b)


# ---------------------------------------------------------------- de monsters: per level een eigen 'kern'
# Elk monster is een functie (x, y, fase) -> teken, x en y van -1 tot 1 over de sprite (12x21 multicolor,
# 2x2 vergroot: 48x42 beeldpunten, dus bijna vierkant). . = doorzichtig, a = $d025, b = eigen kleur ($d028),
# c = $d026. Twee fases = de twee vormen waartussen de engine elke 8 beelden wisselt.
def teken_monster(f, fase):
    rijen = []
    for r in range(21):
        rij = ""
        for c in range(12):
            x = (c + 0.5 - 6) / 6.0
            y = (r + 0.5 - 10.5) / 10.5
            rij += f(x, y, fase)
        rijen.append(rij)
    return rijen


def m_wiek(x, y, fase):
    """een draaiende wiek met zes ronde bladen en een oog in de naaf (molen)"""
    d = math.hypot(x, y)
    if d < 0.34:
        if math.hypot(x / 0.24, y / 0.22) < 1:
            return "." if math.hypot(x / 0.1, y / 0.12) < 1 else "c"
        return "b"
    if d > 0.98:
        return "."
    for i in range(6):                                      # zes bladen, om de beurt in de andere kleur
        hoek = i * math.pi / 3 + fase * math.pi / 6
        bx, by = 0.66 * math.cos(hoek), 0.66 * math.sin(hoek)
        u = (x - bx) * math.cos(hoek) + (y - by) * math.sin(hoek)
        v = -(x - bx) * math.sin(hoek) + (y - by) * math.cos(hoek)
        if math.hypot(u / 0.34, v / 0.2) < 1:
            return "ab"[i % 2]
    return "."

def m_kwal(x, y, fase):
    """een kwal met een stippelhoed en golvende tentakels (onderwater)"""
    if y < 0.12:
        if (x / 0.92) ** 2 + ((y + 0.05) / 0.85) ** 2 < 1 and y < 0.12:
            if y > -0.02:
                return "a"                                  # de zoom
            if math.hypot((abs(x) - 0.32) / 0.13, (y + 0.28) / 0.12) < 1:
                return "."                                  # ogen
            if math.hypot((abs(x) - 0.55) / 0.12, (y + 0.6) / 0.1) < 1 or math.hypot(x / 0.12, (y + 0.72) / 0.1) < 1:
                return "c"
            return "b"
        return "."
    for i, x0 in enumerate((-0.62, -0.2, 0.2, 0.62)):
        golf = 0.16 * math.sin(y * 7 + fase * math.pi + i * 1.3) * (y - 0.1)
        if abs(x - x0 - golf) < 0.11 and y < 0.97 - 0.12 * (i % 2):
            return "a" if i % 3 else "c"
    return "."


def m_vleer(x, y, fase):
    """een vleermuis die met de vleugels slaat (nachtstad)"""
    ax = abs(x)
    if math.hypot(x / 0.3, (y - 0.12) / 0.5) < 1:
        if math.hypot((ax - 0.12) / 0.09, (y + 0.05) / 0.08) < 1:
            return "c"
        if abs(y - 0.18) < 0.04 and ax < 0.1:
            return "."                                      # de bek
        return "b"
    if ax < 0.26 and -0.72 < y < -0.3 and ax > 0.06 + (y + 0.72) * 0.25:
        return "b"                                          # oren
    if 0.22 < ax < 1.0:
        u = (ax - 0.22) / 0.78
        boven = (-0.75 * u if fase == 0 else 0.45 * u) - 0.2
        onder = boven + 0.85 - 0.3 * u - 0.25 * abs(math.sin(u * math.pi * 1.5))
        if boven < y < onder:
            if abs(math.sin(u * math.pi * 1.5)) < 0.18 and y > boven + 0.12:
                return "b"                                  # de vingers
            return "b" if y < boven + 0.14 else "a"
    return "."


def m_kever(x, y, fase):
    """een gehoornde kever met poten die lopen (canyon)"""
    ax = abs(x)
    if math.hypot(x / 0.62, (y - 0.18) / 0.72) < 1:
        if ax < 0.06 and y > -0.3:
            return "."                                      # de naad
        if math.hypot((ax - 0.3) / 0.12, (y - 0.25) / 0.09) < 1 or math.hypot((ax - 0.25) / 0.1, (y - 0.62) / 0.08) < 1:
            return "c"
        return "b"
    if math.hypot(x / 0.34, (y + 0.58) / 0.2) < 1:
        return "." if math.hypot((ax - 0.15) / 0.07, (y + 0.6) / 0.07) < 1 else "a"
    if y < -0.7 and 0.12 < ax < 0.5 and abs(y + 0.72 + (ax - 0.12) * 0.6) < 0.09:
        return "a"                                          # hoorns
    for i, py in enumerate((-0.1, 0.25, 0.6)):
        stap = 0.12 if (i + fase) % 2 else -0.12
        if 0.6 < ax < 0.98 and abs(y - py - (ax - 0.6) * 0.5 - stap * (ax - 0.6) * 2) < 0.07:
            return "a"
    return "."


def m_ijsster(x, y, fase):
    """een zesarmige ijsster die draait en glinstert (bergmeer)"""
    d = math.hypot(x, y)
    if d > 1.0:
        return "."
    th = math.atan2(y, x) + fase * math.pi / 6
    sector = (th + math.pi / 6) % (math.pi / 3) - math.pi / 6       # hoek t.o.v. de dichtstbijzijnde arm
    langs, dwars = d * math.cos(sector), abs(d * math.sin(sector))
    if d < 0.22:
        return "." if d < 0.08 else "c"
    if dwars < 0.11 and langs < 0.95:
        return "a" if langs > 0.82 else "b"
    for t in (0.5, 0.72):
        if abs(dwars - (langs - t) * 0.9) < 0.07 and t < langs < t + 0.2:
            return "c" if fase == 1 and t == 0.72 else "a"
    return "."


def m_vuur(x, y, fase):
    """een vuurgeest: vlammen die flakkeren, twee ogen (vulkaan)"""
    th = math.atan2(y, x)
    d = math.hypot(x, (y - 0.15) * 1.1)
    tong = max(0.0, -math.sin(th)) ** 1.5 * (0.15 + 0.6 * abs(math.sin(th * 4 + fase * 1.3)))
    r = 0.55 + tong
    if d > r:
        return "."
    if math.hypot((abs(x) - 0.2) / 0.1, (y - 0.12) / 0.13) < 1:
        return "."                                          # ogen
    if abs(y - 0.42) < 0.05 and abs(x) < 0.22 - 0.1 * fase:
        return "."                                          # mond
    if d < r * 0.5:
        return "c"
    if d < r * 0.78:
        return "b"
    return "a"


def m_schotel(x, y, fase):
    """een vliegende schotel met een wezen onder de koepel en knipperende lampjes (planeet)"""
    if math.hypot(x / 0.98, (y - 0.25) / 0.27) < 1:
        if abs(y - 0.25) < 0.08:
            k = int((x + 1) * 3.5)
            return "c" if (k + fase) % 2 else "a"
        return "b"
    if math.hypot(x / 0.5, (y - 0.0) / 0.62) < 1 and y < 0.1:
        if math.hypot(x / 0.2, (y + 0.22) / 0.2) < 1:
            return "." if math.hypot((x - 0.05 * (1 - 2 * fase)) / 0.07, (y + 0.22) / 0.09) < 1 else "a"
        return "c"
    if 0.5 < y < 0.85 and abs(x) < 0.5 - (y - 0.5) * 0.5 and fase == 1:
        return "a" if int(y * 20) % 2 else "."                # de straal
    return "."


def m_geest(x, y, fase):
    """een poolgeest met een golvende zoom (noorderlicht)"""
    ax = abs(x)
    zoom = 0.72 + 0.14 * math.sin(x * 9 + fase * math.pi)
    if y > zoom:
        return "."
    if y < -0.1:
        if math.hypot(x / 0.72, (y + 0.1) / 0.85) > 1:
            return "."
    elif ax > 0.72 + 0.12 * y:
        return "."
    if math.hypot((ax - 0.27) / 0.13, (y + 0.22) / 0.2) < 1:
        return "."                                          # ogen
    if math.hypot(x / 0.14, (y - 0.18) / 0.12 / (1 + fase * 0.6)) < 1:
        return "."                                          # mond: oe
    if ax > 0.55 + 0.12 * y or y > zoom - 0.12:
        return "a"
    if math.hypot((ax - 0.48) / 0.12, (y - 0.02) / 0.07) < 1:
        return "c"                                          # blosjes
    return "b"


def m_helm(x, y, fase):
    """een lege ridderhelm met een pluim en gloeiende ogen (kasteel)"""
    ax = abs(x)
    golf = 0.1 * math.sin(fase * math.pi + x * 3)
    if y < -0.55:
        return "a" if ax < 0.22 + (y + 1.0) * 0.15 and y > -0.98 - golf + ax * 0.3 else "."   # pluim
    if math.hypot(x / 0.64, (y + 0.1) / 0.5) < 1 or (y > -0.1 and ax < 0.64 - (y - 0.1) * 0.25 and y < 0.88):
        if abs(y + 0.05) < 0.07 and ax < 0.5:
            if 0.12 < ax < 0.34:
                return "c" if fase == 0 or 0.18 < ax < 0.28 else "."
            return "."
        if abs(y - 0.3) < 0.05 and ax < 0.4 and int((x + 1) * 8) % 2:
            return "."                                      # ademgaten
        if ax < 0.05 and y < -0.15:
            return "a"                                      # de kam
        if math.hypot((ax - 0.48) / 0.07, (y - 0.55) / 0.05) < 1:
            return "a"                                      # klinknagels
        return "b"
    return "."


def m_kikker(x, y, fase):
    """een kikker met uitpuilende ogen en een kwakende keel (waterval)"""
    ax = abs(x)
    if math.hypot((ax - 0.42) / 0.3, (y + 0.42) / 0.3) < 1:
        if math.hypot((ax - 0.42) / 0.19, (y + 0.42) / 0.19) < 1:
            dx = 0.06 if fase else 0.0
            return "." if math.hypot((ax - 0.42 - dx) / 0.09, (y + 0.42) / 0.1) < 1 else "c"
        return "b"
    if math.hypot(x / 0.95, (y - 0.2) / 0.62) < 1:
        if abs(y - 0.22 + 0.2 * (1 - (x / 0.6) ** 2)) < 0.05 and ax < 0.6:
            return "."                                      # de bek
        if fase == 1 and math.hypot(x / 0.4, (y - 0.55) / 0.25) < 1:
            return "c"                                      # de keel bolt op
        if (int((x + 1) * 5) + int((y + 1) * 4)) % 5 == 0 and y < 0.5:
            return "a"                                      # vlekken
        return "b"
    if y > 0.72 and 0.5 < ax < 0.95:
        return "a"                                          # poten
    return "."


def m_wolk(x, y, fase):
    """een boze onweerswolk; in de tweede vorm schiet er een bliksem uit (ballonnen)"""
    wolk = min(math.hypot((x + 0.42) / 0.45, (y + 0.05) / 0.45), math.hypot((x - 0.05) / 0.55, (y + 0.32) / 0.55),
               math.hypot((x - 0.5) / 0.42, (y + 0.02) / 0.42), math.hypot(x / 0.9, (y - 0.15) / 0.3))
    if wolk < 1:
        if math.hypot((abs(x) - 0.25) / 0.11, (y + 0.05) / 0.11) < 1:
            return "."                                      # ogen
        if abs(y + 0.2 - (abs(x) - 0.12) * 0.5) < 0.05 and 0.1 < abs(x) < 0.4:
            return "."                                      # boze wenkbrauwen
        return "a" if y > 0.22 else "b"
    if fase == 1 and 0.4 < y < 1.0:
        bx = 0.1 - (y - 0.4) * 0.6 if y < 0.7 else -0.08 + (y - 0.7) * 0.6
        if abs(x - bx) < 0.1:
            return "c"
    if fase == 0 and 0.45 < y < 0.95 and int((x + 1) * 6) % 3 == 0 and int((y + 1) * 10) % 3 == 0:
        return "c"                                          # druppels
    return "."


def m_kern(x, y, fase):
    """de kern: een stekelige bol met één oog (kust, het eerste monster)"""
    d = math.hypot(x, y)
    hoek = (math.degrees(math.atan2(y, x)) + 360 + fase * 22.5) % 45
    stekel = d < 1.0 and (hoek < 9 or hoek > 36) and d > 0.7
    if math.hypot((x - 0.06 * (1 - 2 * fase)) / 0.17, y / 0.2) < 1:
        return "."
    if math.hypot(x / 0.42, (y + 0.02 * fase) / 0.34) < 1:
        return "c"
    if d < 0.62:
        return "b"
    if d < 0.74 or stekel:
        return "a"
    return "."


# per level (1..12): monster, eigen kleur ($d028), $d025, $d026 -- dezelfde volgorde als VOLGORDE
MONSTERS = [(m_kern, PAARS, ROZE, GEEL),            # kust
            (m_wiek, ORANJE, GEEL, WIT),            # molen
            (m_kwal, ROZE, PAARS, WIT),             # onderwater
            (m_vleer, PAARS, BLAUW, GEEL),          # nachtstad
            (m_kever, GROEN, LGROEN, GEEL),         # canyon
            (m_ijsster, CYAAN, WIT, LBLAUW),        # bergmeer
            (m_vuur, GEEL, ROOD, WIT),              # vulkaan
            (m_schotel, GRIJS, LGROEN, CYAAN),      # planeet
            (m_geest, WIT, CYAAN, ROZE),            # noorderlicht
            (m_helm, LGRIJS, ROOD, GEEL),           # kasteel
            (m_kikker, LGROEN, GROEN, GEEL),        # waterval
            (m_wolk, LGRIJS, GRIJS, GEEL)]          # ballonnen


def monster(n):
    """level n (1..12): de twee vormen (128 bytes) en de drie kleuren"""
    f, eigen, a, c = MONSTERS[n - 1]
    return mc_sprite(teken_monster(f, 0)) + mc_sprite(teken_monster(f, 1)), (eigen, a, c)


def sprites():
    speler = hires_sprite(["...X...", "..XXX..", ".XX.XX.", "XX...XX", ".XX.XX.", "..XXX..", "...X..."])
    speler2 = hires_sprite(["...X...", "..X.X..", ".X.X.X.", "X.XXX.X", ".X.X.X.", "..X.X..", "...X..."])
    vonk_a = hires_sprite(["...XX...", "...XX...", "..XXXX..", "XXX..XXX", "XXX..XXX", "..XXXX..", "...XX...", "...XX..."])
    vonk_b = hires_sprite(["X......X", ".XX..XX.", ".XXXXXX.", "..X..X..", "..X..X..", ".XXXXXX.", ".XX..XX.", "X......X"])
    lont_a = hires_sprite(["...X...", ".X.X.X.", "..XXX..", "XXXXXXX", "..XXX..", ".X.X.X.", "...X..."])
    lont_b = hires_sprite([".......", "X..X..X", "..XXX..", ".XXXXX.", "..XXX..", "X..X..X", "......."])
    # de jager (src/jager.asm): een ster die draait, in knipperende kleuren
    jager_a = hires_sprite(["...X...", "...X...", "..XXX..", "XXX.XXX", "..XXX..", "...X...", "...X..."])
    jager_b = hires_sprite(["X.....X", ".X...X.", "..XXX..", "..X.X..", "..XXX..", ".X...X.", "X.....X"])
    # het prisma (src/prisma.asm): een geslepen steen, 11x11, midden op (5, 5); de tweede vorm schittert
    prisma_a = hires_sprite([".....X.....", "....XXX....", "...XX.XX...", "..XX.X.XX..", ".XX.XXX.XX.",
                             "XX.XXXXX.XX", ".XX.XXX.XX.", "..XX.X.XX..", "...XX.XX...", "....XXX....",
                             ".....X....."])
    prisma_b = hires_sprite([".....X.....", "....X.X....", "...X.X.X...", "..X.XXX.X..", ".X.XX.XX.X.",
                             "X.XX.X.XX.X", ".X.XX.XX.X.", "..X.XXX.X..", "...X.X.X...", "....X.X....",
                             ".....X....."])
    kern = monster(1)[0]
    return [speler, kern[:64], kern[64:], vonk_a, vonk_b, lont_a, lont_b, speler2, jager_a, jager_b,
            prisma_a, prisma_b]


def stroom_eind(data, i):
    """index net voorbij het eindteken van de LZ-stroom die op i begint"""
    while data[i]:
        t = data[i]
        i += 1 + (t if t < 128 else 2)
    return i + 1


def zet_monster(n):
    """het monster van level n als vierde LZ-stroom achter de drie beeldstromen van l<n>.prg (vervangt een
    eerdere): de engine pakt hem uit in de spriteblokken van de kern"""
    pad = UIT / f"l{n}.prg"
    data = pad.read_bytes()
    i = 2
    for _ in range(3):
        i = stroom_eind(data, i)
    vormen, _ = monster(n)
    z = lz(vormen)
    assert unlz(z) == vormen
    data = data[:i] + z
    assert len(data) - 2 <= LAADMAX, f"l{n}.prg past niet in de laadbuffer"
    pad.write_bytes(data)
    return len(data) - 2


# ---------------------------------------------------------------- hoofdprogramma
def voorbeeld(index, pad):
    Image.fromarray(cb.RGB[index].astype(np.uint8)).resize((MW * 4, H * 2), Image.NEAREST).save(pad)


def maak_beeld(n, naam):
    t0 = time.time()
    img, mat, omzet = beelden.SCENES[naam]()
    bm, sc, kl, _, index = c64omzet.schilder_omzetten(img, mat=mat, **omzet)
    stromen = [lz(x) for x in (bm, sc, kl)]
    for z, x in zip(stromen, (bm, sc, kl)):
        assert unlz(z) == x, "LZ klopt niet"
    data = b"".join(stromen)
    if n == 0:
        (UIT / "titel.lz").write_bytes(data)
    else:
        assert len(data) <= LAADMAX, f"{naam}: {len(data)} bytes past niet in de laadbuffer"
        (UIT / f"l{n}.prg").write_bytes(LAADBUF.to_bytes(2, "little") + data)   # het monster: zet_monster
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W * 2, H * 2), Image.BILINEAR).save(
        VOORBEELD / f"bron{n:02d}.png")
    voorbeeld(index, VOORBEELD / f"beeld{n:02d}.png")
    np.save(VOORBEELD / f"index{n:02d}.npy", index)
    print(f"beeld {n} ({naam:10s}) {time.time() - t0:4.1f} s  bitmap {len(stromen[0])}  scherm {len(stromen[1])}"
          f"  kleur {len(stromen[2])}  = {len(data)} bytes", flush=True)


def main():
    # numpy met Apple Accelerate meldt bij matmul soms valse deling-door-nul-waarschuwingen
    warnings.filterwarnings("ignore", message=".*encountered in matmul")
    UIT.mkdir(parents=True, exist_ok=True)
    VOORBEELD.mkdir(parents=True, exist_ok=True)
    keus = sys.argv[1:] or VOLGORDE
    if keus == ["sprites"]:                    # alleen sprites en font, de beelden blijven staan
        keus = []
    for naam in keus:
        if naam not in VOLGORDE:
            sys.exit(f"onbekende scène {naam}; kies uit {' '.join(VOLGORDE)}")
    for n, naam in enumerate(VOLGORDE):
        if naam in keus:
            maak_beeld(n, naam)
    # overzichtsplaat 3x3
    plaat = Image.new("RGB", (MW * 2 * 3 + 8, H * 3 + 8), (40, 40, 40))
    for n in range(len(VOLGORDE)):
        pad = VOORBEELD / f"index{n:02d}.npy"
        if not pad.exists():
            continue
        rgb = Image.fromarray(cb.RGB[np.load(pad)].astype(np.uint8)).resize((MW * 2, H), Image.NEAREST)
        plaat.paste(rgb, ((n % 3) * (MW * 2 + 4), (n // 3) * (H + 4)))
    plaat.save(VOORBEELD / "overzicht.png")
    data = b"".join(sprites())
    (UIT / "sprites.bin").write_bytes(data)
    print(f"sprites: {len(data) // 64} blokken")
    # de monsters: in elk levelbestand, de kleuren als drie tabellen (eigen, $d025, $d026) voor het programma
    groot = [zet_monster(n) for n in range(1, len(VOLGORDE))]
    kleuren = [monster(n)[1] for n in range(1, len(VOLGORDE))]
    (UIT / "monsterkleur.bin").write_bytes(bytes(k[j] for j in range(3) for k in kleuren))
    print(f"monsters: {len(kleuren)}, levelbestanden {min(groot)}..{max(groot)} bytes")
    (UIT / "font.bin").write_bytes(lettertype.font())
    print("font: 64 tekens")


if __name__ == "__main__":
    main()
