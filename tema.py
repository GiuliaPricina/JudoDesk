"""Aspetto grafico dell'applicazione: palette colori e foglio di stile (QSS).

Per cambiare i colori basta modificare la palette qui sotto: tutta l'interfaccia si adegua.
"""
import os
import struct
import tempfile
import zlib

PALETTE = {
    "HEADER1": "#1f2a44",       # fascia in alto: inizio sfumatura (blu notte)
    "HEADER2": "#3f63b5",       # fascia in alto: fine sfumatura
    "SFONDO": "#f3f5fa",        # sfondo della finestra
    "CARD": "#ffffff",          # sfondo dei riquadri
    "BORDO": "#e1e6f0",
    "TESTO": "#1f2a44",
    "TESTO2": "#6b7690",        # testo secondario
    "ACCENTO": "#4a7bd0",       # colore principale (pulsanti, selezione)
    "ACCENTO_SCURO": "#3a68b8",
    "ACCENTO_CHIARO": "#e8effb",
    "OK": "#1e8449",
    "ATTENZIONE": "#d68910",
    "ERRORE": "#c0392b",
    "ERRORE_CHIARO": "#fdecea",
    "RIGA": "#f5f7fc",           # rettangolo del nome in lista (normale)
    "BORDO_RIGA": "#e6eaf4",
    "ROSSO_CHIARO": "#fbdad6",   # rettangolo del nome: certificato scaduto
    "BORDO_ROSSO": "#f0b8b1",
    "GIALLO_CHIARO": "#fdf0c4",  # rettangolo del nome: certificato in scadenza
    "BORDO_GIALLO": "#efd98f",
}

_QSS = """
* { font-family: "Segoe UI", "SF Pro Text", "Helvetica Neue", Arial, sans-serif; font-size: 13px; color: @TESTO; }
QMainWindow, QDialog { background: @SFONDO; }
QWidget#corpo { background: @SFONDO; }
QLabel { background: transparent; }

/* --- fascia in alto --- */
QFrame#header { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 @HEADER1, stop:1 @HEADER2); border: none; }
QLabel#titoloApp { color: white; font-size: 21px; font-weight: 700; }
QToolButton#cerchioPiu { background: @ACCENTO; border: none; border-radius: 17px; }
QToolButton#cerchioPiu:hover { background: @ACCENTO_SCURO; }
QToolButton#cerchio { background: white; border: 2px solid @ACCENTO; border-radius: 17px; }
QToolButton#cerchio:hover { background: @ACCENTO_CHIARO; }

/* --- ricerca e ordinamento: semplici righe, senza riquadro --- */
QLineEdit#ricerca, QComboBox#ordinamento { background: transparent; border: none; border-bottom: 2px solid @BORDO; border-radius: 0; padding: 6px 4px; }
QLineEdit#ricerca:focus, QComboBox#ordinamento:focus { border: none; border-bottom: 2px solid @ACCENTO; }
QComboBox#ordinamento { font-weight: 600; }

/* --- riquadri e testi --- */
QFrame#card { background: @CARD; border: 1px solid @BORDO; border-radius: 12px; }
QFrame#popup { background: @CARD; border: 1px solid @BORDO; border-radius: 10px; }
QLabel#titoloSezione { color: @TESTO2; font-size: 11px; font-weight: 700; }
QLabel#nomeGrande { font-size: 23px; font-weight: 700; }
QLabel#valore { font-size: 16px; font-weight: 600; }
QLabel#secondario { color: @TESTO2; }
QLabel#titoloDialogo { font-size: 17px; font-weight: 700; }
QLabel#vuoto { color: @TESTO2; font-size: 14px; }

/* --- campi di input --- */
QLineEdit, QComboBox, QDateEdit { background: white; border: 1px solid @BORDO; border-radius: 8px; padding: 7px 10px; min-height: 18px; }
QLineEdit:focus, QComboBox:focus, QDateEdit:focus { border: 1px solid @ACCENTO; }
QComboBox::drop-down, QDateEdit::drop-down { border: none; width: 24px; }
QComboBox::down-arrow, QDateEdit::down-arrow { image: url("@FRECCIA"); width: 12px; height: 8px; }
QComboBox QAbstractItemView { background: white; border: 1px solid @BORDO; selection-background-color: @ACCENTO_CHIARO; selection-color: @TESTO; outline: none; }
QComboBox:disabled, QDateEdit:disabled { background: #f0f2f7; color: #a5adbf; }

/* --- pulsanti --- */
QPushButton { background: white; border: 1px solid @BORDO; border-radius: 8px; padding: 8px 16px; font-weight: 600; }
QPushButton:hover { background: @ACCENTO_CHIARO; }
QPushButton:disabled { background: #f0f2f7; color: #a5adbf; }
QPushButton[ruolo="primario"] { background: @ACCENTO; border: 1px solid @ACCENTO; color: white; }
QPushButton[ruolo="primario"]:hover { background: @ACCENTO_SCURO; border: 1px solid @ACCENTO_SCURO; }
QPushButton[ruolo="primario"]:disabled { background: #b9c7e6; border: 1px solid #b9c7e6; color: white; }
QPushButton[ruolo="pericolo"] { background: white; border: 1px solid #efc3be; color: @ERRORE; }
QPushButton[ruolo="pericolo"]:hover { background: @ERRORE_CHIARO; }
QPushButton[ruolo="pericolo"]:disabled { background: #f0f2f7; border: 1px solid @BORDO; color: #a5adbf; }

/* --- lista --- */
QListWidget { background: transparent; border: none; outline: none; }  /* le righe le disegna DelegatoPersona (widgets.py) */

/* --- tabella --- */
QTableWidget { background: white; border: 1px solid @BORDO; border-radius: 8px; selection-background-color: @ACCENTO_CHIARO; selection-color: @TESTO; outline: none; }
QTableWidget::item { padding: 4px 8px; border: none; border-bottom: 1px solid #eef1f7; }
QHeaderView::section { background: #f6f8fc; border: none; border-bottom: 1px solid @BORDO; padding: 7px 8px; font-weight: 600; color: @TESTO2; }

/* --- barre di scorrimento e varie --- */
QScrollArea { border: none; background: transparent; }
QWidget#dettaglioInterno { background: transparent; }
QSplitter::handle { background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #c9d1e3; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QToolTip { background: @TESTO; color: white; border: none; padding: 5px 8px; }
"""


def _crea_freccia(colore="#6b7690"):
    """Disegna la freccetta dei menu a tendina in un piccolo PNG nella cartella temporanea.
    Ritorna il percorso, oppure None se non è possibile scrivere il file."""
    try:
        w, h, sub = 14, 9, 4  # dimensioni e sovracampionamento per i bordi morbidi
        r, g, b = (int(colore[i:i + 2], 16) for i in (1, 3, 5))
        righe = bytearray()
        for y in range(h):
            righe.append(0)  # filtro PNG "nessuno"
            for x in range(w):
                dentro = 0
                for sy in range(sub):
                    for sx in range(sub):
                        px, py = x + (sx + 0.5) / sub, y + (sy + 0.5) / sub
                        # triangolo con la punta in basso: da (1,1.5)-(13,1.5) a (7,7.5)
                        if 1.5 <= py <= 7.5 and abs(px - 7) <= 7.5 - py:
                            dentro += 1
                righe += bytes((r, g, b, round(255 * dentro / (sub * sub))))

        def blocco(tipo, dati):
            corpo = tipo + dati
            return struct.pack(">I", len(dati)) + corpo + struct.pack(">I", zlib.crc32(corpo) & 0xFFFFFFFF)

        png = (b"\x89PNG\r\n\x1a\n"
               + blocco(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
               + blocco(b"IDAT", zlib.compress(bytes(righe), 9))
               + blocco(b"IEND", b""))
        percorso = os.path.join(tempfile.gettempdir(), "judodesk_freccia.png")
        with open(percorso, "wb") as f:
            f.write(png)
        return percorso.replace("\\", "/")
    except OSError:
        return None


def _costruisci():
    qss = _QSS
    freccia = _crea_freccia(PALETTE["TESTO2"])
    if freccia:
        qss = qss.replace("@FRECCIA", freccia)
    else:  # senza il file si tolgono semplicemente le regole che lo usano
        qss = "\n".join(r for r in qss.split("\n") if "@FRECCIA" not in r)
    # si sostituiscono prima i nomi più lunghi (ACCENTO_SCURO prima di ACCENTO)
    for nome in sorted(PALETTE, key=len, reverse=True):
        qss = qss.replace("@" + nome, PALETTE[nome])
    return qss


STILE = _costruisci()