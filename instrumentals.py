#!/usr/bin/env python3
"""Setzt die Anfänge der Instrumentalstücke mit LilyPond und schreibt instrumentals/alle.tex.

  1. Jeden Stückanfang als ABC-Datei in den Ordner instrumentals/ legen. Dateiname = Titel,
     eine Zahl davor bestimmt die Reihenfolge:  instrumentals/01 Tam Lin.abc
     Unterordner werden zu Gruppen:             instrumentals/1 Bal Folk/05 Tam Lin.abc

         M: 4/4
         L: 1/8
         K: Dmin
         |:A,2DA, FA,DA,|B,2DB, FB,DB,|C2EC GCEC|FEDC A,DDC|

     Gesetzt wird genau das, was in der Datei steht (üblich: Auftakt und vier Takte).
     Wer lieber selbst LilyPond schreibt, legt stattdessen "01 Tam Lin.ly" ab
     (erste Zeilen: \\version "2.24.0" und \\include "stil.ily").
  2. python3 instrumentals.py        (braucht LilyPond; nur geänderte Stücke werden neu gesetzt)
  3. liederbuch.tex kompilieren

Die fertigen Notenzeilen liegen als PDF in instrumentals/noten/.
"""
import re, shutil, subprocess, sys, unicodedata
from fractions import Fraction
from pathlib import Path

STUFEN = "cdefgab"
MODI = {"": "major", "maj": "major", "ion": "major", "m": "minor", "min": "minor", "aeo": "minor",
        "dor": "dorian", "mix": "mixolydian", "phr": "phrygian", "lyd": "lydian", "loc": "locrian"}
MODI_DE = {"major": "-Dur", "minor": "-Moll", "dorian": " dorisch", "mixolydian": " mixolydisch",
           "phrygian": " phrygisch", "lydian": " lydisch", "locrian": " lokrisch"}
QUINTEN = {"major": 0, "minor": -3, "dorian": -2, "mixolydian": -1, "phrygian": -4, "lydian": 1, "locrian": -5}
TON = re.compile(r"(\^\^|\^|__|_|=)?([A-Ga-gz])([,']*)(\d*)(/*)(\d*)")


def tonart(k):
    """ABC-Tonart -> (LilyPond-Ton, Modus, Vorzeichen je Stufe)"""
    m = re.match(r"\s*([A-G])([#b]?)\s*([A-Za-z]*)", k)
    if not m:
        sys.exit(f"Tonart nicht verstanden: K:{k}")
    modus = MODI.get(m[3].lower()[:3] if m[3].lower() != "m" else "m")
    if modus is None:
        sys.exit(f"Tonart nicht verstanden: K:{k}")
    grund = m[1].lower() + {"#": "is", "b": "es", "": ""}[m[2]]
    quinte = ["f", "c", "g", "d", "a", "e", "b"].index(m[1].lower()) - 1 + {"#": 7, "b": -7, "": 0}[m[2]]
    n = quinte + QUINTEN[modus]                       # Anzahl Kreuze (+) oder Be (-)
    vz = {s: 0 for s in STUFEN}
    for s in "fcgdaeb"[:max(n, 0)]:
        vz[s] = 1
    for s in "beadgcf"[:max(-n, 0)]:
        vz[s] = -1
    return grund, modus, vz


def tonart_deutsch(grund, modus):
    name = {"b": "h", "bes": "b", "es": "es", "as": "as"}.get(grund, grund)
    if modus != "minor":
        name = name[0].upper() + name[1:]
    return name + MODI_DE[modus]


def dauer(d):
    """Bruchteil einer Ganzen -> LilyPond-Dauern (mehrere = mit Haltebogen verbinden)"""
    aus = []
    while d > 0:
        for basis in (1, 2, 4, 8, 16, 32, 64):
            for punkte, faktor in ((2, Fraction(7, 4)), (1, Fraction(3, 2)), (0, Fraction(1))):
                if Fraction(1, basis) * faktor <= d:
                    aus.append(str(basis) + "." * punkte); d -= Fraction(1, basis) * faktor
                    break
            else:
                continue
            break
        else:
            sys.exit("Notenlänge nicht darstellbar")
    return aus


def abc_zu_ly(text, datei):
    kopf, noten = {}, []
    for z in text.replace("\r", "").split("\n"):
        m = re.match(r"\s*([A-Za-z]):\s*(.*?)\s*$", z)
        if m and not re.match(r"\s*\|:", z):
            kopf[m[1].upper()] = m[2]
        elif z.strip() and not z.lstrip().startswith("%"):
            noten.append(z)
    s = " ".join(noten)
    s = re.sub(r'"[^"]*"', "", s)                     # Akkordsymbole
    s = re.sub(r"\{[^}]*\}", "", s)                   # Vorschläge
    s = re.sub(r"![a-zA-Z0-9.<>()+]+!|\+[a-zA-Z0-9]+\+", "", s)
    s = re.sub(r"[~.!HLMOPSTuv\\]", "", s)            # Verzierungen, Zeilenumbrüche

    takt = kopf.get("M", "4/4").strip()
    takt = {"C": "4/4", "C|": "2/2"}.get(takt, takt)
    z_, n_ = (int(x) for x in takt.split("/"))
    voll = Fraction(z_, n_)
    einheit = Fraction(*(int(x) for x in kopf["L"].split("/"))) if "L" in kopf else \
        (Fraction(1, 16) if voll < Fraction(3, 4) else Fraction(1, 8))
    grund, modus, vz = tonart(kopf.get("K", "C"))

    aus, takte, im_takt, lokal = [], [], Fraction(0), {}
    triole, punktiert, i = 0, None, 0
    faktor_triole = Fraction(1)

    def strich(art):
        nonlocal im_takt, lokal
        takte.append(im_takt)
        im_takt, lokal = Fraction(0), {}
        if art:
            aus.append(f'\\bar "{art}"')
        elif aus and not aus[-1].startswith("\\bar"):
            aus.append("|")

    def hoehe(vorz, buchst, okt):
        stufe = buchst.lower()
        if vorz:
            lokal[buchst + okt] = {"^": 1, "^^": 2, "_": -1, "__": -2, "=": 0}[vorz]
        alter = lokal.get(buchst + okt, vz[stufe])
        name = stufe + {1: "is", 2: "isis", -1: "es", -2: "eses", 0: ""}[alter]
        name = name.replace("ees", "es").replace("aes", "as")
        hoch = (2 if buchst.islower() else 1) + okt.count("'") - okt.count(",")
        return name + ("'" * hoch if hoch > 0 else "," * -hoch)

    while i < len(s):
        c = s[i]
        if c.isspace():
            i += 1
        elif s.startswith("|:", i) or s.startswith("[|:", i):
            if im_takt: strich(None)
            aus.append('\\bar ".|:"'); i += 2 + (c == "[")
        elif s.startswith("::", i) or s.startswith(":|:", i) or s.startswith(":||:", i):
            strich(":..:"); i += len(re.match(r":\|*:", s[i:])[0])
        elif s.startswith(":|", i):
            strich(":|."); i += 2
            if i < len(s) and s[i] in "]|": i += 1
        elif s.startswith("||", i) or s.startswith("|]", i):
            strich("||" if s[i + 1] == "|" else "|."); i += 2
        elif c == "|" or c == "[" and i + 1 < len(s) and s[i + 1].isdigit():
            if c == "|" and im_takt: strich(None)
            i += 1
            if i < len(s) and s[i].isdigit() or c == "[":
                break                                 # Klammer 1/2: der Anfang endet hier
        elif c == "(" and i + 1 < len(s) and s[i + 1].isdigit():
            p = int(s[i + 1]); triole = p; i += 2
            faktor_triole = Fraction(2, 3) if p == 3 else Fraction(3, 2) if p == 2 else Fraction(3, 4) if p == 4 else Fraction(1)
            aus.append("\\tuplet %d/%d {" % (p, {3: 2, 2: 3, 4: 3}.get(p, p)))
        elif c in "()":
            if c == ")" and aus: aus[-1] += ")"
            else: aus.append("§(")                    # Bogenanfang hängt an der nächsten Note
            i += 1
        elif c == "-":
            if aus: aus[-1] += "~"
            i += 1
        elif c in "<>":
            n = len(re.match(r"[<>]+", s[i:])[0]); punktiert = (c, n); i += n
        else:
            bruch = lambda z, sch, n: Fraction(int(z or 1), int(n) if n else 2 ** len(sch))
            akkord, mk = None, re.match(r"\[([^\]|]+)\](\d*)(/*)(\d*)", s[i:])
            if mk:                                    # Doppelgriff [Ae]: Länge vom ersten Ton
                akkord = [x for x in TON.finditer(mk[1]) if x[2] != "z"]
                if not akkord:
                    sys.exit(f"{datei}: ABC nicht verstanden bei »{s[i:i + 12]}«")
                i += mk.end()
                lang = bruch(*akkord[0].groups()[3:]) * bruch(mk[2], mk[3], mk[4]) * einheit
                vorz = buchst = okt = None
            else:
                m = TON.match(s, i)
                if not m:
                    sys.exit(f"{datei}: ABC nicht verstanden bei »{s[i:i + 12]}«")
                i = m.end()
                vorz, buchst, okt, zaehler, schraeg, nenner = m.groups()
                lang = bruch(zaehler, schraeg, nenner) * einheit
            if punktiert:                             # a>b: erste Note länger, zweite kürzer
                art, n = punktiert; punktiert = None
                name_v, rest_v = aus.pop().split("§")
                mv = re.match(r"([\d/]+)(.*)", rest_v)
                alt = Fraction(mv[1])
                lang_f, kurz_f = 2 - Fraction(1, 2 ** n), Fraction(1, 2 ** n)
                alt_neu = alt * (lang_f if art == ">" else kurz_f)
                lang *= kurz_f if art == ">" else lang_f
                im_takt += alt_neu - alt
                aus.append(f"{name_v}§{alt_neu}{mv[2]}")
            if triole:
                lang *= faktor_triole
            if akkord:
                name = "<" + " ".join(hoehe(*x.groups()[:3]) for x in akkord) + ">"
            else:
                name = "r" if buchst == "z" else hoehe(vorz, buchst, okt)
            sichtbar = lang / faktor_triole if triole else lang
            aus.append(name + "§" + str(sichtbar))
            im_takt += lang
            if triole:
                triole -= 1
                if not triole:
                    aus.append("}")
    if im_takt:
        takte.append(im_takt)

    # Dauern einsetzen, Bogenanfänge an die folgende Note hängen
    fertig, bogen = [], False
    for a in aus:
        if a == "§(":
            bogen = True
        elif "§" in a:
            name, rest = a.split("§")
            m = re.match(r"([\d/]+)(.*)", rest)
            teile = dauer(Fraction(m[1]))
            if name == "r":
                fertig.append(" ".join("r" + t for t in teile) + m[2].replace("~", ""))
            else:
                fertig.append("~ ".join(name + t for t in teile) + ("(" if bogen else "") + m[2])
            bogen = False
        else:
            fertig.append(a)
    while fertig and fertig[-1] == "|":
        fertig.pop()
    auftakt = ""
    if len(takte) > 1 and takte[0] < voll:
        auftakt = f"\\partial 1*{takte[0].numerator}/{takte[0].denominator} "
    zeit = f"\\time {takt}"
    ly = ('\\version "2.24.0"\n\\include "stil.ily"\n'
          f"{{ \\key {grund} \\{modus} {zeit} {auftakt}\n  " + " ".join(fertig) + "\n}\n")
    return ly, tonart_deutsch(grund, modus)


def tonart_aus_ly(text):
    m = re.search(r"\\key\s+([a-g](?:is|es|s)?)\s*\\(\w+)", text)
    return tonart_deutsch(m[1], m[2]) if m and m[2] in MODI_DE else ""


def tex(s):
    return re.sub(r"([&%#_$])", r"\\\1", s)


def main():
    hier = Path(__file__).resolve().parent
    quelle, ziel = hier / "instrumentals", hier / "instrumentals" / "noten"
    ziel.mkdir(parents=True, exist_ok=True)
    zahl = lambda s: [int(x) if x.isdigit() else 0 for x in re.findall(r"^\d*", s)] + [s.lower()]
    dateien = sorted([p for p in quelle.rglob("*") if p.suffix in (".abc", ".ly") and p.is_file()
                      and ziel not in p.parents],
                     key=lambda p: [zahl(t) for t in p.relative_to(quelle).parts[:-1]] + [[1], zahl(p.name)])
    lilypond = shutil.which("lilypond")
    liste, benutzt, gruppe = [], set(), None
    for d in dateien:
        titel = unicodedata.normalize("NFC", re.sub(r"^\d+[\s._-]*", "", d.stem))
        kurz = unicodedata.normalize("NFD", titel.lower().replace("ß", "ss"))
        kurz = re.sub(r"[^a-z0-9]+", "-", "".join(c for c in kurz if not unicodedata.combining(c))).strip("-")
        text = d.read_text(encoding="utf-8")
        if d.suffix == ".abc":
            m = re.search(r"^\s*T:\s*(.+?)\s*$", text, re.M)
            titel = m[1] if m else titel
            ly, ton = abc_zu_ly(text, d.name)
        else:
            ly, ton = text, tonart_aus_ly(text)
        m = re.search(r"^\s*%+\s*Tonart:\s*(.+?)\s*$", text, re.M)
        ton = m[1] if m else ton
        lyfile, pdf = ziel / f"{kurz}.ly", ziel / f"{kurz}.pdf"
        benutzt.add(kurz)
        neu = not lyfile.exists() or lyfile.read_text(encoding="utf-8") != ly
        stil = quelle / "stil.ily"
        if neu or not pdf.exists() or pdf.stat().st_mtime < stil.stat().st_mtime:
            if not lilypond:
                sys.exit("LilyPond fehlt (brew install lilypond); ohne es bleiben die vorhandenen Noten-PDFs gültig.")
            lyfile.write_text(ly, encoding="utf-8")
            roh = ziel / f"{kurz}.roh"
            r = subprocess.run([lilypond, "--silent", "-dno-point-and-click", f"--include={quelle}",
                                "-o", str(roh), str(lyfile)], capture_output=True, text=True)
            rohpdf = Path(str(roh) + ".pdf")
            if r.returncode or not rohpdf.exists():
                lyfile.unlink(missing_ok=True)
                sys.exit(f"LilyPond-Fehler in {d.name}:\n{r.stderr}")
            r = subprocess.run(["pdfcrop", "--margins", "0 1 0 1", str(rohpdf), str(pdf)], capture_output=True, text=True)
            rohpdf.unlink()
            if r.returncode:
                lyfile.unlink(missing_ok=True)
                sys.exit(f"pdfcrop-Fehler in {d.name}:\n{r.stdout}{r.stderr}")
            print(f"  gesetzt      {d.name}")
        else:
            print(f"  unverändert  {d.name}")
        ordner = d.relative_to(quelle).parts[:-1]
        if ordner and ordner != gruppe:               # Unterordner = Gruppe mit Überschrift
            gruppe = ordner
            name = unicodedata.normalize("NFC", re.sub(r"^\d+[\s._-]*", "", ordner[-1]))
            liste.append(f"\\instrumentalgruppe{{{tex(name)}}}")
        liste.append(f"\\instrumental{{{tex(titel)}}}{{{tex(ton)}}}{{instrumentals/noten/{kurz}}}")
    for p in ziel.iterdir():                          # Reste gelöschter Stücke aufräumen
        if p.suffix in (".ly", ".pdf") and p.stem not in benutzt:
            p.unlink()
    (quelle / "alle.tex").write_text("% Wird von instrumentals.py geschrieben – nicht von Hand ändern.\n"
                                     + "\n".join(liste) + "\n", encoding="utf-8")
    print(f"{len(benutzt)} Stücke in instrumentals/alle.tex")


if __name__ == "__main__":
    main()
