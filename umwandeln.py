#!/usr/bin/env python3
"""Wandelt Akkord-Texte im Ultimate-Guitar-Stil (Akkorde über dem Text) in Lied-Dateien um.

  1. Jedes Lied als Textdatei in den Ordner roh/ legen. Dateiname = Liedtitel,
     eine Zahl davor bestimmt die Reihenfolge:  roh/01 Mein Lied.txt
     Unterordner werden zu Kapiteln:            roh/2 Balladen/01 Mein Lied.txt
  2. python3 umwandeln.py
  3. liederbuch.tex kompilieren

Fertige Dateien in lieder/ werden nicht überschrieben (Korrekturen bleiben erhalten).
Alles neu erzeugen:  python3 umwandeln.py --neu
"""
import re, sys, unicodedata
from pathlib import Path

AKK = r"\(?[A-H][#b]?(?:m|maj|min|dim|aug|sus|add|\+|°|[0-9#b/()-])*(?:/[A-H][#b]?)?\)?\*?"
AKKORD = re.compile(rf"^{AKK}$")
WDH = re.compile(r"^\(?(?:[x×](\d+)|(\d+)[x×])\)?$")          # Wiederholung: 2x, x2, (2×)
FUELLER = re.compile(r"^(\||\|\||->|~+|-+|N\.?C\.?)$")
KOPF = re.compile(r"^\s*\[([^\]]{2,40})\]\s*$")
NAMEN = r"Intro|Verse|Vers|Strophe|Pre-?Chorus|Chorus|Refrain|Bridge|Interlude|Instrumental|Solo|Outro|Final|Ending"
PRAEFIX = re.compile(rf"^(\s*)((?:{NAMEN})(?:\s*\d+)?)\s*:(?=\s|$)", re.I)
TAB = re.compile(r"^\s*[A-Ha-h]?\s*\|[-0-9hpbx~/\\|. ]*-{3,}")
UMLAUT = re.compile(r"(?:Ã.|â€.)")


def ist_akkordzeile(z):
    t = z.split()
    return bool(t) and all(AKKORD.match(x) or FUELLER.match(x) or WDH.match(x) for x in t) and any(AKKORD.match(x) for x in t)


def saeubern(text):
    def reparieren(m):
        for kod in ("cp1252", "latin-1"):
            try:
                return m[0].encode(kod).decode("utf-8")
            except UnicodeError:
                pass
        return m[0]
    text = UMLAUT.sub(reparieren, text.replace("\r", "").replace("\ufeff", ""))
    text = unicodedata.normalize("NFC", text).replace("\u00a0", " ").expandtabs(8)
    # Windows-Sonderzeichen („“ – …), die als Steuerzeichen U+0080–U+009F gelandet sind
    text = re.sub("[\x80-\x9f]", lambda m: bytes([ord(m[0])]).decode("cp1252", "ignore"), text)
    return re.sub(r"[\u200b-\u200f]", "", text).replace("´", "'").replace("`", "'")


def tex(s):
    s = s.replace("[", "(").replace("]", ")").replace("\\", "")
    s = re.sub(r"([&%$#_{}])", r"\\\1", s).replace("~", " ").replace("^", "")
    s = re.sub(r'"([^"]*)"', r"„\1“", s).replace('"', "''")
    return re.sub(r" {2,}", " ", s)


def mit_klammern(z):
    """Textzeile mit Akkorden in eckigen Klammern (Wir [Am]lie[G]fen): Akkorde bleiben stehen."""
    teile = re.split(r"\[(" + AKK + r")\]", z)
    return re.sub(r" {2,}", " ", "".join(f"[{t}]" if i % 2 else tex(t) for i, t in enumerate(teile)))


def verbinden(akk, text):
    """Akkordzeile und Textzeile spaltengenau zusammenführen."""
    stellen = [(m.start(), m[0].rstrip("*")) for m in re.finditer(r"\S+", akk) if AKKORD.match(m[0])]
    text = text.rstrip()
    aus, pos = "", 0
    for spalte, a in stellen:
        s = min(spalte, len(text))
        # knapp neben einem Wortanfang: auf den Wortanfang rücken
        if s < len(text):
            if text[s] == " ":
                while s < len(text) and text[s] == " ":
                    s += 1
            elif s >= 1 and text[s - 1] != " " and (s == 1 or text[s - 2] == " "):
                s -= 1
        s = max(s, pos)
        aus += tex(text[pos:s]) + (" " if s == len(text) and not aus.endswith("] ") else "") + f"[{a}]"
        if s == len(text):
            aus += " "
        pos = s
    return re.sub(r" {2,}", " ", (aus + tex(text[pos:])).strip())


def einlesen(text, melden):
    """-> Kopfangaben, Liste von (Abschnittsname, [Blöcke]); Block = Liste von ('a'|'t', Zeile)."""
    info, teile, akk, start = {}, [], None, False
    block = []

    def block_zu():
        nonlocal block
        if block and teile:
            teile[-1][1].append(block)
        block = []

    def leer_akk():
        nonlocal akk
        if akk is not None:
            block.append(("a", " ".join(WDH.sub(lambda m: (m[1] or m[2]) + "x", x) for x in akk.split()
                                        if AKKORD.match(x) or x == "|" or WDH.match(x))))
            akk = None

    for z in text.split("\n"):
        z = re.sub(r"(?<![A-Za-z])([A-H][#b]?)M(7|9|11|13) {0,2}(?=\s|$)", r"\1maj\2", z).rstrip()   # BbM7 = Bbmaj7, Spalten bleiben
        if not start:
            for k, v in re.findall(r"(Capo|Von|Worte|Weise|Herkunft|Tonart|Doppelseite)\s*:\s*([^\n]*)", z, re.I):
                info[k.lower()] = v.strip()
            m = re.match(r"^\s*(\S.*?)\s{2,}by\s+(\S.*)$", z)
            if m:
                info.setdefault("von", m[2].strip())
        m = KOPF.match(z)
        p = PRAEFIX.match(z)
        if m and (re.search(NAMEN, m[1], re.I) or not start):
            leer_akk(); block_zu(); teile.append((m[1].strip(), [])); start = True
            continue
        if p:
            block_zu(); teile.append((p[2].strip(), [])); start = True
            z = " " * p.end() + z[p.end():]
        if not start:
            continue
        if re.match(r"^\s*Varied\s", z):
            z = re.sub("Varied", "      ", z)
        if TAB.match(z):
            if "tab" not in info:
                melden("Tabulatur weggelassen"); info["tab"] = "1"
            akk = None
            continue
        if z.strip() in ("X", "x"):
            continue
        if re.match(r"^\s*\([^)]*(chords?|sings?|Akkord|gegriffen|high|low)[^)]*\)\s*$", z, re.I):
            melden("Anmerkung weggelassen: Zeile in Klammern"); continue
        if not z.strip():
            leer_akk(); block_zu()
        elif ist_akkordzeile(z):
            leer_akk(); akk = z
        else:
            block.append(("t", verbinden(akk, z) if akk is not None else mit_klammern(z.strip())))
            akk = None
    leer_akk(); block_zu()
    return info, teile


def nur_text(bloecke):
    t = " ".join(z for b in bloecke for art, z in b if art == "t")
    return re.sub(r"[\W_]+", " ", re.sub(r"\[[^\]]*\]", "", t)).strip().lower()


def ausgeben(titel, info, teile):
    akkorde = [a for _, bl in teile for b in bl for art, z in b
               for a in (re.findall(r"\[([^\]]+)\]", z) if art == "t" else z.split()) if AKKORD.match(a)]
    grund = {re.match(r"\(?([A-H][#b]?m?)", a)[1] for a in akkorde}
    opt = ["eingabe = international"]
    capo = re.match(r"\d+", info.get("capo", ""))
    if capo:
        opt.append(f"capo = {capo[0]}")
    for k, ziel in (("von", "herkunft"), ("herkunft", "herkunft"), ("worte", "text"), ("weise", "musik"), ("tonart", "tonart")):
        if info.get(k):
            opt.append(f"{ziel} = {{{tex(info[k])}}}")
    if info.get("doppelseite", "").lower() in ("ja", "true", "1"):
        opt.append("doppelseite = true")
    if grund & {"Fm", "Cm", "Gm", "Bbm", "Ebm"} and any("#" in g for g in grund) \
            and not any(g[1:2] == "b" for g in grund):   # stehen schon b im Rohtext, gilt dessen Schreibweise
        opt.append("vorzeichen = b")          # As, B, Es statt Gis, Ais, Dis
    o = ["\\begin{lied}[", *("  " + x + "," for x in opt), f"]{{{tex(titel)}}}", ""]
    refrains, letzter_text = [], None

    def umgebung(name, block, arg=""):
        o.append(f"\\begin{{{name}}}{arg}")
        for art, z in block:
            o.append("  " + (z if art == "t" else " ".join(f"[{a}]" for a in z.split() if a != "|")))
        o.extend([f"\\end{{{name}}}", ""])

    for name, bl in teile:
        # einzelne Zeile am Anfang eines Abschnitts gehört zum nächsten Block
        if len(bl) > 1 and len(bl[0]) == 1 and bl[0][0][0] == "t" and any(a == "t" for a, _ in bl[1]):
            bl = [bl[0] + bl[1]] + bl[2:]
        ref = bool(re.search(r"chorus|refrain", name, re.I)) and not re.search(r"pre", name, re.I)
        strophe = bool(re.match(r"vers|strophe", name, re.I))
        if not bl:
            # leerer Abschnitt: nur der Verweis, z. B. "[Intro]" allein = Intro noch einmal spielen
            schild = "Refrain" if ref else {"interlude": "Zwischenspiel", "instrumental": "Zwischenspiel"}.get(name.lower(), name)
            o.extend([f"\\wdhteil{{{tex(schild)}}}", ""])
            continue
        if ref and nur_text(bl):
            t = nur_text(bl)
            if t in refrains and (t == refrains[0] or t == letzter_text):
                mal = re.search(r"\(?(?:[x×](\d+)|(\d+)[x×])\)?$", name)      # "[Chorus 2x]"
                n = int(mal[1] or mal[2]) if mal else 1
                vor = re.match(r"\\wdhrefrain(?:\[(\d+)\])?$", o[-2]) if len(o) > 1 and o[-1] == "" else None
                if vor:                                   # Refrain direkt hintereinander: zusammenzählen
                    n += int(vor[1] or 1); del o[-2:]
                o.extend(["\\wdhrefrain" + (f"[{n}]" if n > 1 else ""), ""])
                continue
            refrains.append(t); letzter_text = t
        erster = True
        for b in bl:
            if all(a == "a" for a, _ in b):
                # "[Instrumental 2x]": ganzer Teil wird wiederholt
                w = re.match(r"^(.*?)\s*\(?(?:[x×](\d+)|(\d+)[x×])\)?$", name)
                basis, mal = (w[1], w[2] or w[3]) if w else (name, "")
                schild = {"interlude": "Zwischenspiel", "instrumental": "Zwischenspiel"}.get(re.sub(r"\s*\d+$", "", basis).lower(), basis)
                schild = schild if not (ref or strophe) else ""
                # ganzer Teil wiederholt: Name mit (2×) auf eigener Zeile, Folgen bündig darunter
                eigen = bool(schild) and erster and bool(mal)
                if eigen:
                    o.append(f"\\wdhteil{'[' + mal + ']' if mal else ''}{{{schild}}}")
                for i, (_, z) in enumerate(b):
                    kopf = "*" if i or eigen else f"[{schild if erster else ''}]"
                    z = re.sub(r"\|\s*(\d+x)", r"\1", z.strip(" |"))      # kein Taktstrich vor (2×)
                    o.append(f"\\akkordfolge{kopf}{{{z}}}")
                o.append("")
                erster = False if schild else erster
                continue
            if ref:
                umgebung("refrain" if erster else "refrain*", b)
            elif strophe:
                umgebung("strophe" if erster else "strophe*", b)
            elif erster:
                umgebung("teil", b, f"{{{tex(name)}}}")
            else:
                umgebung("refrain*", b)
            erster = False
    o.append("\\end{lied}")
    return "\n".join(o) + "\n"


def main():
    hier = Path(__file__).resolve().parent
    roh, ziel = hier / "roh", hier / "lieder"
    dateien = sorted(roh.rglob("*.txt"), key=lambda p: [int(x) if x.isdigit() else 0 for x in re.findall(r"^\d*", str(p.relative_to(roh).parts[0]))] + [str(p).lower()])
    if not dateien:
        sys.exit("Keine .txt-Dateien in roh/ gefunden.")
    liste, kapitel = [], None
    for d in dateien:
        ohne_zahl = lambda s: re.sub(r"^\d+[\s._-]*", "", s)
        titel = unicodedata.normalize("NFC", ohne_zahl(d.stem))
        kurz = titel.lower()
        for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
            kurz = kurz.replace(a, b)
        kurz = re.sub(r"[^a-z0-9]+", "-", kurz).strip("-") or "lied"
        kap = ohne_zahl(d.parent.name) if d.parent != roh else None
        if kap and kap != kapitel:
            liste.append(f"\n\\kapitel{{{tex(kap)}}}"); kapitel = kap
        liste.append(f"\\input{{lieder/{kurz}}}")
        aus = ziel / f"{kurz}.tex"
        if aus.exists() and "--neu" not in sys.argv:
            print(f"  unverändert  {aus.name}"); continue
        bytes_ = d.read_bytes()
        try:
            text = bytes_.decode("utf-8")
        except UnicodeDecodeError:
            text = bytes_.decode("cp1252")
        hinweise = []
        info, teile = einlesen(saeubern(text), hinweise.append)
        if not teile:
            print(f"  ÜBERSPRUNGEN {d.name}: kein Abschnitt wie [Verse 1] gefunden"); liste.pop(); continue
        aus.write_text(ausgeben(titel, info, teile), encoding="utf-8")
        print(f"  erstellt     {aus.name}" + "".join(f"\n               Hinweis: {h}" for h in dict.fromkeys(hinweise)))
    (ziel / "alle.tex").write_text("% von umwandeln.py erzeugt\n" + "\n".join(liste) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
