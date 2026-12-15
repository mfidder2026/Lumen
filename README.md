# LUMEN

Een eigen snij-en-claimspel (Qix-genre) voor de Commodore 64, in 6502-assembly met Kick Assembler, PAL.
Twaalf geschilderde velden, twaalf monsters, en de vijf beste scores met naam op de diskette.

<p align="center">
  <img src="docs/beelden/spel.gif" width="640" alt="Level 9, noorderlicht: lijnen snijden het donker in tot het hele beeld licht is">
</p>

## Hoe het speelt

Het veld is donker; jij loopt over de lichte rand. Druk op vuur en snij met een richting een lijn het donker
in. Kom je terug op het licht, dan wordt het stuk zonder monster licht en daar verschijnt een stuk van het
beeld. Bij 75 % licht is het level gehaald en zie je het hele beeld; elk procent erboven geeft bonus.

- **Het monster** en de **vonken** zwerven door het donker. Raken ze je lijn terwijl je snijdt, dan ben je
  een leven kwijt. Vonken in een stuk dat je claimt zijn gevangen.
- **De jager** loopt over de rand. Op de rand ben je dus niet vanzelf veilig; in het donker komt hij niet.
- **De lont:** sta je tijdens het snijden een seconde stil, dan brandt hij vanaf het begin van je lijn
  naar je toe. Weer bewegen dooft hem.
- **Het prisma** verschijnt af en toe in het donker. Claim het stuk waar het staat: de vijanden bevriezen,
  je krijgt 5000 punten of een leven erbij, al naar zijn kleur.
- Na level 12 begint het spel opnieuw bij het eerste veld, maar sneller.
- Kom je in de **vijf beste**, dan kies je na game over een naam van drie tekens (omhoog/omlaag en vuur).
  Het spel schrijft de lijst op de diskette en toont hem op het titelscherm.

<p>
  <img src="docs/beelden/spel1.png" width="49%" alt="Level 1: de vuurtoren, 64 % licht">
  <img src="docs/beelden/spel2.png" width="49%" alt="De canyon: een lijn snijdt het donker in, met de kever">
  <img src="docs/beelden/spel3.png" width="49%" alt="Level 11: de waterval, met de kikker in het donker">
  <img src="docs/beelden/spel4.png" width="49%" alt="Level 12: de ballonnen, met de onweerswolk">
</p>

## De twaalf velden

Elk veld heeft een eigen beeld en een eigen monster, met twee vormen en drie eigen kleuren. Zo ziet de C64
de beelden als het hele veld licht is:

<table>
  <tr>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level01.png" alt="Level 1: een rotskust met een vuurtoren"><br>
      <b>1 · Vuurtoren</b><br>
      <img src="docs/beelden/monster01.png" height="42" alt="Het monster: de kern"><br>
      <sub>een rotskust met een vuurtoren; het monster: de kern</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level02.png" alt="Level 2: een molen langs de vaart, met bollenvelden"><br>
      <b>2 · Molen</b><br>
      <img src="docs/beelden/monster02.png" height="42" alt="Het monster: een bloemwiek"><br>
      <sub>een molen langs de vaart, met bollenvelden; het monster: een bloemwiek</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level03.png" alt="Level 3: koraal, vissen en zeewier"><br>
      <b>3 · Onder water</b><br>
      <img src="docs/beelden/monster03.png" height="42" alt="Het monster: een kwal"><br>
      <sub>koraal, vissen en zeewier; het monster: een kwal</sub>
    </td>
  </tr>
  <tr>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level04.png" alt="Level 4: een skyline die in het water spiegelt"><br>
      <b>4 · Stad bij nacht</b><br>
      <img src="docs/beelden/monster04.png" height="42" alt="Het monster: een vleermuis"><br>
      <sub>een skyline die in het water spiegelt; het monster: een vleermuis</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level05.png" alt="Level 5: rotsbogen en cactussen"><br>
      <b>5 · Canyon</b><br>
      <img src="docs/beelden/monster05.png" height="42" alt="Het monster: een kever"><br>
      <sub>rotsbogen en cactussen; het monster: een kever</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level06.png" alt="Level 6: bergen, dennen en een hut aan het meer"><br>
      <b>6 · Bergmeer</b><br>
      <img src="docs/beelden/monster06.png" height="42" alt="Het monster: een ijsster"><br>
      <sub>bergen, dennen en een hut aan het meer; het monster: een ijsster</sub>
    </td>
  </tr>
  <tr>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level07.png" alt="Level 7: lava onder de sterren"><br>
      <b>7 · Vulkaan</b><br>
      <img src="docs/beelden/monster07.png" height="42" alt="Het monster: een vuurgeest"><br>
      <sub>lava onder de sterren; het monster: een vuurgeest</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level08.png" alt="Level 8: een geringde planeet en kristallen"><br>
      <b>8 · Planeet</b><br>
      <img src="docs/beelden/monster08.png" height="42" alt="Het monster: een vliegende schotel"><br>
      <sub>een geringde planeet en kristallen; het monster: een vliegende schotel</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level09.png" alt="Level 9: een hut aan een bevroren fjord"><br>
      <b>9 · Noorderlicht</b><br>
      <img src="docs/beelden/monster09.png" height="42" alt="Het monster: een poolgeest"><br>
      <sub>een hut aan een bevroren fjord; het monster: een poolgeest</sub>
    </td>
  </tr>
  <tr>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level10.png" alt="Level 10: een kasteel op de heuvel bij zonsondergang"><br>
      <b>10 · Burcht</b><br>
      <img src="docs/beelden/monster10.png" height="42" alt="Het monster: een ridderhelm"><br>
      <sub>een kasteel op de heuvel bij zonsondergang; het monster: een ridderhelm</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level11.png" alt="Level 11: een waterval in een rotskloof"><br>
      <b>11 · Waterval</b><br>
      <img src="docs/beelden/monster11.png" height="42" alt="Het monster: een kikker"><br>
      <sub>een waterval in een rotskloof; het monster: een kikker</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <img src="docs/beelden/level12.png" alt="Level 12: heteluchtballonnen boven de akkers"><br>
      <b>12 · Ballonnen</b><br>
      <img src="docs/beelden/monster12.png" height="42" alt="Het monster: een onweerswolk"><br>
      <sub>heteluchtballonnen boven de akkers; het monster: een onweerswolk</sub>
    </td>
  </tr>
</table>

Alle beelden en monsters zijn voor dit spel gemaakt. De beelden zijn eigen 3D-scènes, omgezet naar
multicolor-bitmap zoals een C64-tekenaar werkt: kleurladders, vlakke banden en raster alleen op de
overgangen. Zie [docs/LUMEN.md](docs/LUMEN.md#de-beelden).

## Spelen

Haal `lumen-<versie>.d64` bij de [laatste release](../../releases/latest) en start hem in VICE of op een
C64 met 1541:

```bash
x64sc -autostart lumen-v0.4.0.d64
```

Start de diskette, niet een losse `.prg`: het spel laadt zijn velden van de schijf (met een eigen
snellader, en de gewone KERNAL-routines als het niet anders kan) en schrijft er de topscore op. Op een
echte C64 laadt `LOAD"*",8,1` en `RUN` eerst een laadscherm met een balk die per blok groeit; daarna laadt
het spel zelf (zo'n 45 seconden met een gewone 1541).

**Besturing:** joystick in poort 2, de cursortoetsen of W A S D, met SPATIE als vuur. Vuur + richting snijdt
het donker in. P = pauze, RUN/STOP = terug naar de titel.

<p align="center">
  <img src="docs/beelden/titel.png" width="640" alt="Het titelbeeld van LUMEN">
</p>

## Bouwen

Nodig: Java 8 of nieuwer, Kick Assembler 5.25 (`KickAss.jar`, van [theweb.dk](https://theweb.dk/KickAssembler/))
en zsh (op macOS standaard).

```bash
KICKASS_JAR=/pad/naar/KickAss.jar ./build.sh lumen.asm
```

Dat maakt `build/lumen.prg` en `build/lumen.d64`. Zonder `KICKASS_JAR` zoekt `build.sh` de jar op een paar
bekende plekken; `./build.sh --help` toont de opties. Op Windows kan het ook zonder zsh, met Kick Assembler
direct: zie [docs/LUMEN.md](docs/LUMEN.md#bouwen-en-testen).

De beelden en monsters in `data/lumen/` zijn gemaakt met `tools/maakkunst.py` (Python 3 met numpy en
Pillow) en staan in de repo, zodat de build ze niet opnieuw hoeft te renderen. De plaatjes in deze README
komen uit `tools/readmebeelden.py` (uit dezelfde bestanden als het spel) en `tools/readmegif.py` (een
opname uit VICE).

## Testen

`tools/speeltest.py` start een kopie van de diskette in VICE en speelt het spel via een testbyte, met
scenario's voor snijden, laden (ook met de echte 1541-emulatie), de snellader, de jager, het prisma en de
vijf beste scores. Zie [docs/LUMEN.md](docs/LUMEN.md#bouwen-en-testen).

## Build en release

GitHub Actions bouwt de diskette bij elke push naar `main` (artefact `lumen-d64` bij de run). Een tag `v*`
maakt een release met de diskette erbij; de tekst komt uit `docs/releases/<tag>.md`:

```bash
git tag v0.4.0 && git push origin v0.4.0
```

## Meer

Ontwerp, geheugenkaart, snellader, testresultaten en wat nog niet af is: [docs/LUMEN.md](docs/LUMEN.md).
