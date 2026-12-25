# LARP-Liederbuch

Liederbuch mit Akkorden für Gitarre und Irish Bouzouki (GDAD), gesetzt mit LaTeX.

## Buch erzeugen (build / compile)

`make` wandelt die Texte aus `roh/` um und baut `liederbuch.pdf`. Nötig sind Python 3 und eine volle TeX-Distribution mit latexmk. Ohne make geht es mit `python3 umwandeln.py` und danach zweimal `pdflatex liederbuch.tex`. Für Overleaf packt `make zip` alles in ein Archiv zum Hochladen (Compiler pdfLaTeX).

Das Buch kann dann aus der erzugten PDF Datei gedruckt werden mit den folgenden Einstellungen: A4, beidseitig, bei 100 % Vergrößerung.

## Lied hinzufügen

Die einfachste Version, um neue Lieder hinzuzufügen ist es den Text als `roh/12 Titel.txt` speichern. Der Dateiname ist der Titel, die Zahl bestimmt die Reihenfolge und Unterordner werden Kapitel. Das Format ist das von Ultimate Guitar, mit Abschnitten in eckigen Klammern und Akkorden über dem Text. Hier ein Beispiel

```
Von: Name
Capo: 2

[Intro]
Dm  Am  G  Am  2x

[Verse 1]
Am            G
Erste Zeile des Lieds

[Chorus]
     F          C
Erste Zeile des Refrains
```

Zusätzlich können im Rohtext noch Optionen angegeben werden.

| Im Rohtext | Wirkung |
|---|---|
| `Doppelseite: ja` im Kopf | Lied beginnt auf einer linken Seite |
| `Dm  Am  G  2x` | Akkordfolge ohne Text, im Buch mit (2×) |
| `(2×)` am Zeilenende | Zeile zweimal singen |
| `[Chorus 2x]` | Teil zweimal |
| `[Intro]` ohne Zeilen darunter | Verweis auf den Teil, ohne ihn auszuschreiben |
| `Wir [A7sus2]lie[G]fen` | Akkorde im Text, wenn sie enger stehen als ihre Namen breit sind |

Akkorde stehen im Rohtext englisch (`Bm`, `Bb`) und erscheinen im Buch deutsch (Hm, B). Ein Refrain mit gleichem Text wird beim zweiten Mal zum Verweis.

`make` überschreibt vorhandene Dateien in `lieder/` nicht. Nach einer Änderung am Rohtext also die zugehörige Datei in `lieder/` löschen und `make` erneut starten. `make neu` erzeugt alle Lieder neu und verwirft dabei Handkorrekturen.

## Lied von Hand bearbeiten

Die fertigen Lieder liegen in `lieder/`, alle Optionen zeigt `lieder/_vorlage.tex`. Eine Zeile in der Datei ist eine Zeile im Buch. Der Akkord steht in eckigen Klammern vor der Silbe (`Be[G]ginn`). Am Ende einer Textzeile darf kein `%` stehen.

Es gibt die Umgebungen `strophe`, `strophe*` (ohne Nummer), `refrain` und `teil{Name}`, dazu `\akkordfolge[Intro]{Am G | F 2x}`, `\wdhrefrain` und `\wdhteil{Bridge}`. Im Liedkopf lassen sich unter anderem `capo = 3`, `transponieren = -3`, `spalten = 1` und `doppelseite = true` setzen.

## Einstellungen

In `liederbuch.tex` stehen Schriftgröße, Bundrand (`inner=25mm`), Spaltenzahl und die Instrumente für die Griffbilder (`instrumente={gitarre,bouzouki}`). Schriften und Abstände stehen in Abschnitt 2 von `larplied.sty`, die Griffbilder in `larpgriffe.tex` und `larpgriffe-bouzouki.tex`.

## Deckseite

`make deckseite` erzeugt den Titel für den Holzdeckel als `deckseite.pdf` und `deckseite.svg` in A4. Mit einem Lasergravierer kann aus der SVG Datei in Leder oder Holz der Titel gebrannt werden. Format, Rand, Schrift und Titeltext stehen oben in `deckseite.tex`. Mit `\umrisstrue` kommt die Blattkante als rote Linie zum Ausrichten dazu. Diese Ebene muss man im Laserprogramm nicht ausgeben, damit sie nicht versehentlich gedruckt wird.
