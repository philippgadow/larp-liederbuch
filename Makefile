# LARP-Liederbuch
#   make            Lieder aus roh/ umwandeln und liederbuch.pdf bauen
#   make lieder     nur roh/*.txt -> lieder/*.tex (vorhandene bleiben erhalten)
#   make neu        alle Lied-Dateien neu erzeugen (überschreibt Korrekturen!)
#   make noten      Anfänge der Instrumentalstücke aus instrumentals/ setzen (braucht LilyPond)
#   make pdf        nur kompilieren, ohne umzuwandeln
#   make deckseite  deckseite.pdf und deckseite.svg für den Lasergravierer bauen
#   make watch      bei jeder Änderung automatisch neu kompilieren
#   make zip        ZIP für Overleaf („New Project > Upload Project“)
#   make clean      Hilfsdateien löschen, PDF bleibt
#   make distclean  Hilfsdateien und PDF löschen

HAUPT   := liederbuch
PYTHON  ?= python3
LATEXMK ?= latexmk
SVGBAU  := .deckseite-svg
LATEXFLAGS := -pdf -interaction=nonstopmode -halt-on-error -file-line-error

.PHONY: all lieder neu noten pdf deckseite watch zip clean distclean

all: lieder noten pdf deckseite

lieder:
	$(PYTHON) umwandeln.py

neu:
	$(PYTHON) umwandeln.py --neu

noten:
	$(PYTHON) instrumentals.py

pdf:
	$(LATEXMK) $(LATEXFLAGS) $(HAUPT).tex

# Das SVG entsteht über DVI: dvisvgm macht aus den Buchstaben reine Pfade,
# danach werden Breite und Höhe von pt in mm umgeschrieben.
deckseite:
	$(LATEXMK) $(LATEXFLAGS) deckseite.tex
	mkdir -p $(SVGBAU)
	latex -interaction=nonstopmode -halt-on-error -output-directory=$(SVGBAU) deckseite.tex >/dev/null
	dvisvgm --no-fonts=1 --bbox=papersize --verbosity=1 -o deckseite.svg $(SVGBAU)/deckseite.dvi
	perl -pi -e "s/\b(width|height)='([\d.]+)pt'/sprintf(q(%s='%.3fmm'),\$$1,\$$2*25.4\/72)/ge" deckseite.svg

watch: lieder
	$(LATEXMK) $(LATEXFLAGS) -pvc $(HAUPT).tex

zip: lieder
	rm -f $(HAUPT).zip
	zip -r $(HAUPT).zip $(HAUPT).tex deckseite.tex larplied.sty larpgriffe.tex larpgriffe-bouzouki.tex lieder \
		instrumentals/alle.tex instrumentals/noten/*.pdf

clean:
	$(LATEXMK) -c $(HAUPT).tex deckseite.tex
	rm -rf $(SVGBAU)

distclean:
	$(LATEXMK) -C $(HAUPT).tex deckseite.tex
	rm -rf $(SVGBAU)
	rm -f $(HAUPT).zip deckseite.svg
