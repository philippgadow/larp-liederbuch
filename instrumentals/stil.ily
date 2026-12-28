% Gemeinsames Aussehen der Stückanfänge (wird von jeder Notendatei eingebunden).
% Jede Datei ergibt genau eine Notenzeile ohne Titel und Fußzeile; instrumentals.py
% schneidet das PDF danach mit pdfcrop auf die Zeile zu.
#(set-global-staff-size 17)
\paper {
  indent = 0
  line-width = 168\mm        % etwas schmaler als der Satzspiegel des Buchs (170 mm)
  ragged-right = ##t         % kurze Anfänge werden nicht auf volle Breite gezogen
  tagline = ##f
  print-page-number = ##f
}
\layout {
  \context { \Score
    \omit BarNumber
    \override NonMusicalPaperColumn.line-break-permission = ##f   % immer nur ein System
  }
}
