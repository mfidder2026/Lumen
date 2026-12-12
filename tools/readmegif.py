#!/usr/bin/env python3
"""readmegif.py — de geanimeerde GIF voor README.md: een level spelen tot het beeld helemaal licht is.

Start een kopie van build/lumen.d64 in VICE (zoals tools/speeltest.py), haalt level 1 meteen, en speelt
dan op het gekozen level een vaste reeks snijlijnen. De kern staat stil rechts in het donker (hij beweegt
wel zijn twee vormen), vonken, jager en prisma staan uit; vlak voor het laatste vakje zet het script de
geclaimde cellen net onder 75 %, zodat het level met dat vakje gehaald is. Elke twee stappen een
schermfoto, in dezelfde monitorsessie, zodat de C64 tussen de foto's niet doorloopt. De foto's worden een
GIF van het beeld zonder rand.

    python tools/readmegif.py                 # docs/beelden/spel.gif, level 9
    python tools/readmegif.py --level 11
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import speeltest as st  # noqa: E402
from speeltest import OP, NEER, LINKS, RECHTS, VUUR, NIETS  # noqa: E402

# de snijlijnen (invoer, stappen) vanaf de startplek (40, 45); de kern begint rechts in het donker
ROUTE = [
    (VUUR | OP, 20), (VUUR | LINKS, 40),               # linksonder: (0..40, 25..45)
    (OP, 25), (RECHTS, 20), (VUUR | NEER, 25),         # linksboven: (0..20, 0..25)
    (RECHTS, 20), (VUUR | OP, 25),                     # (20..40, 0..25): de linkerhelft is licht
    (NEER, 35), (VUUR | RECHTS, 39),                   # de strook onderaan rechts (40..79, 35..45)
    (OP, 35), (LINKS, 19), (VUUR | NEER, 10), (VUUR | RECHTS, 19),     # rechtsboven (60..79, 0..10)
    (LINKS, 19), (OP, 10), (LINKS, 20), (NEER, 10), (VUUR | RECHTS, 20),  # (40..60, 0..10)
    (LINKS, 20), (NEER, 14),                           # naar (40, 24)
]
# het laatste vakje (40..46, 24..30): met geclaimd vlak onder 75 % is het level daarmee gehaald
SLOT = [(VUUR | RECHTS, 6), (VUUR | NEER, 6), (VUUR | LINKS, 6)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", type=int, default=9)
    ap.add_argument("--uit", default=str(ROOT / "build" / "gif"))
    a = ap.parse_args()
    uit = Path(a.uit)
    for oud in uit.glob("g*.png"):
        oud.unlink()
    spel = st.Spel(uit)
    fotos = []

    def foto():
        pad = (uit / f"g{len(fotos):04d}.png").resolve()
        fotos.append(pad)
        return f'screenshot "{pad}" 2'

    def stuk(invoer, n, per=2):
        t, v = spel.sym["testinv"], spel.sym["verplaats"]
        cmds = [f"> {t:04x} {invoer:02x}"]
        for i in range(n):
            cmds.append(f"until {v:04x}")
            if i % per == per - 1:
                cmds.append(foto())
        cmds.append(f"> {t:04x} {NIETS:02x}")
        spel.mon.run(cmds)

    def wacht(beelden, elke=4):
        for _ in range(beelden // elke):
            spel.beelden(elke)
            spel.mon.run([foto()])

    try:
        spel.beelden(60)
        st.start_level(spel)
        if a.level > 1:
            st.geladen(spel, 1)
            st.level_halen(spel, a.level)
            st.geladen(spel, a.level)
        spel.houd(NIETS, 100)
        st.vijanden_stil(spel)
        wacht(24)
        for invoer, n in ROUTE:
            stuk(invoer, n)
            if invoer & VUUR:
                wacht(8)
            t = spel.lees("px", "py", "levens", "pct", "slen")
            print(f"{invoer:02x} x{n}: {t}")
        # de rest tot 75 %: het laatste stuk zoals level_halen (het donker rechts in het midden)
        doel = 2574 - 20
        spel.zet("geclaimd", doel & 0xFF, doel >> 8)
        for invoer, n in SLOT:
            stuk(invoer, n)
        wacht(160, 4)
        print("eind:", spel.lees("level", "levens", "pct"))
    finally:
        spel.stop()
    time.sleep(1)
    maak_gif([p for p in fotos if p.exists()], ROOT / "docs" / "beelden" / "spel.gif")


def maak_gif(fotos, naar, schaal=2):
    """de foto's (VICE, 384 x 272 met rand) zonder rand, 2x vergroot, met precies de kleuren die erin
    voorkomen; elk beeld 80 ms (twee stappen van de speler = vier beelden van de C64), het eind 3,5 s"""
    beelden = [np.asarray(Image.open(p).convert("RGB").crop((32, 35, 352, 235))) for p in fotos]
    kleuren = np.unique(np.concatenate([b.reshape(-1, 3) for b in beelden]), axis=0)
    palet = Image.new("P", (1, 1))
    palet.putpalette(kleuren.flatten().tolist() + [0] * (768 - kleuren.size))
    q = [Image.fromarray(b).resize((320 * schaal, 200 * schaal), Image.NEAREST)
         .quantize(palette=palet, dither=Image.Dither.NONE) for b in beelden]
    duur = [80] * len(q)
    duur[0], duur[-1] = 800, 3500
    q[0].save(naar, save_all=True, append_images=q[1:], duration=duur, loop=0, optimize=True, disposal=1)
    print(f"{naar}: {len(q)} beelden, {len(kleuren)} kleuren, {naar.stat().st_size // 1024} KB")

if __name__ == "__main__":
    main()
