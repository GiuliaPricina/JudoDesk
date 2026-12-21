"""Aspetto grafico dell'applicazione: palette colori e foglio di stile (QSS).

Per cambiare i colori basta modificare la palette qui sotto: tutta l'interfaccia si adegua.
"""
import os
import re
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
* { font-family: "Segoe UI", "SF Pro Text", "Helvetica Neue", Arial, sans-serif; font-size: 15px; color: @TESTO; }
QMainWindow, QDialog { background: @SFONDO; }
QWidget#corpo { background: @SFONDO; }
QLabel { background: transparent; }

/* --- fascia in alto --- */
QFrame#header { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 @HEADER1, stop:1 @HEADER2); border: none; }
QLabel#titoloApp { color: white; font-size: 27px; font-weight: 700; }

/* --- controlli nella barra blu: +, ordinamento, direzione, ricerca, impostazioni, download --- */
QToolButton#cerchioPiu { background: white; border: none; border-radius: 21px; }
QToolButton#cerchioPiu:hover { background: @ACCENTO_CHIARO; }
QToolButton#direzione, QToolButton#strumento { background: transparent; border: none; border-radius: 10px; }
QToolButton#direzione:hover, QToolButton#strumento:hover { background: rgba(255, 255, 255, 22%); }
QLineEdit#ricerca, QComboBox#ordinamento { background: transparent; color: white; border: none; border-bottom: 2px solid rgba(255, 255, 255, 45%); border-radius: 0; padding: 8px 6px; }
QLineEdit#ricerca:focus, QComboBox#ordinamento:focus { border: none; border-bottom: 2px solid white; }
QLineEdit#ricerca { placeholder-text-color: rgba(255, 255, 255, 65%); selection-background-color: rgba(255, 255, 255, 35%); }
QComboBox#ordinamento { font-weight: 600; }
QComboBox#ordinamento::down-arrow { image: url("@FRECCIA_CHIARA"); width: 12px; height: 8px; }

/* --- pulsante con taccuino e penna --- */
QToolButton#modifica { background: white; border: 1px solid @BORDO; border-radius: 10px; }
QToolButton#modifica:hover { background: @ACCENTO_CHIARO; }
QToolButton#modifica:disabled { background: #f0f2f7; }

/* --- riquadri e testi --- */
QFrame#card { background: @CARD; border: 1px solid @BORDO; border-radius: 12px; }
QLabel#titoloSezione { color: @TESTO2; font-size: 13px; font-weight: 700; }
QLabel#nomeGrande { font-size: 29px; font-weight: 700; }
QLabel#valore { font-size: 20px; font-weight: 600; }
QLabel#secondario { color: @TESTO2; }
QLabel#titoloDialogo { font-size: 24px; font-weight: 700; }
QLabel#vuoto { color: @TESTO2; font-size: 14px; }

/* --- campi di input --- */
QLineEdit, QComboBox, QDateEdit { background: white; border: 1px solid @BORDO; border-radius: 8px; padding: 10px 13px; min-height: 22px; }
QLineEdit:focus, QComboBox:focus, QDateEdit:focus { border: 1px solid @ACCENTO; }
QComboBox { combobox-popup: 0; }  /* l'elenco si apre sotto il campo, come un normale menu a tendina */
QComboBox::drop-down, QDateEdit::drop-down { border: none; width: 24px; }
QComboBox::down-arrow, QDateEdit::down-arrow { image: url("@FRECCIA"); width: 12px; height: 8px; }
QComboBox QAbstractItemView { background: white; color: @TESTO; border: 1px solid @BORDO; selection-background-color: @ACCENTO_CHIARO; selection-color: @TESTO; outline: none; padding: 4px; }
QComboBox QAbstractItemView::item { min-height: 36px; padding-left: 8px; }
QComboBox:disabled, QDateEdit:disabled { background: #f0f2f7; color: #a5adbf; }

/* --- pulsanti --- */
QPushButton { background: white; border: 1px solid @BORDO; border-radius: 9px; padding: 10px 20px; font-weight: 600; }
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
QTableWidget::item { padding: 6px 10px; border: none; border-bottom: 1px solid #eef1f7; }
QHeaderView::section { background: #f6f8fc; border: none; border-bottom: 1px solid @BORDO; padding: 9px 10px; font-weight: 600; color: @TESTO2; }

/* --- finestre di dialogo: testi e campi più grandi --- */
QDialog QLabel { font-size: 17px; }
QDialog QLabel#titoloDialogo { font-size: 25px; }
QDialog QLineEdit, QDialog QComboBox { font-size: 18px; padding: 12px 15px; min-height: 26px; }
QDialog QPushButton { font-size: 17px; padding: 12px 28px; min-width: 110px; }
QLineEdit[errore="true"] { border: 2px solid @ERRORE; background: @ERRORE_CHIARO; }
QToolButton#calendario { background: white; border: 1px solid @BORDO; border-radius: 9px; }
QToolButton#calendario:hover { background: @ACCENTO_CHIARO; }
QDialog QRadioButton { font-size: 17px; spacing: 10px; }
QDialog QLabel#sezione { font-size: 13px; font-weight: 700; color: @TESTO2; }
QMessageBox QLabel { font-size: 17px; }
QMessageBox QPushButton { font-size: 16px; padding: 10px 26px; min-width: 100px; }

/* --- calendario a comparsa --- */
QMenu#menuCalendario { background: white; border: 1px solid @BORDO; border-radius: 10px; padding: 8px; }
QCalendarWidget QWidget#qt_calendar_navigationbar { background: #f6f8fc; }
QCalendarWidget QToolButton { color: @TESTO; font-size: 17px; font-weight: 600; background: transparent; border: none; padding: 7px 12px; border-radius: 7px; }
QCalendarWidget QToolButton:hover { background: @ACCENTO_CHIARO; }
QCalendarWidget QSpinBox { font-size: 17px; }
QCalendarWidget QAbstractItemView:enabled { font-size: 17px; color: @TESTO; background: white; selection-background-color: @ACCENTO; selection-color: white; outline: none; }
QCalendarWidget QAbstractItemView:disabled { color: #b3bacb; }

/* --- barre di scorrimento e varie --- */
QScrollArea { border: none; background: transparent; }
QWidget#dettaglioInterno { background: transparent; }
QSplitter::handle { background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #c9d1e3; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QToolTip { background: @TESTO; color: white; border: none; padding: 5px 8px; }
"""


def _crea_freccia(colore, nome_file):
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
        percorso = os.path.join(tempfile.gettempdir(), nome_file)
        with open(percorso, "wb") as f:
            f.write(png)
        return percorso.replace("\\", "/")
    except OSError:
        return None


def stile(dimensione=15):
    """Il foglio di stile dell'applicazione. 'dimensione' è la grandezza in px del testo normale (di default 15):
    tutte le altre grandezze dei caratteri (titoli, popup...) si ingrandiscono o riducono in proporzione."""
    qss = _QSS
    freccia = _crea_freccia(PALETTE["TESTO2"], "judodesk_freccia.png")
    freccia_chiara = _crea_freccia("#dbe5fa", "judodesk_freccia_chiara.png")
    if freccia and freccia_chiara:
        qss = qss.replace("@FRECCIA_CHIARA", freccia_chiara).replace("@FRECCIA", freccia)
    else:  # senza il file si tolgono semplicemente le regole che lo usano
        qss = "\n".join(r for r in qss.split("\n") if "@FRECCIA" not in r)
    # si sostituiscono prima i nomi più lunghi (ACCENTO_SCURO prima di ACCENTO)
    for nome in sorted(PALETTE, key=len, reverse=True):
        qss = qss.replace("@" + nome, PALETTE[nome])
    # tutte le dimensioni dei caratteri in proporzione a quella base
    fattore = dimensione / 15
    return re.sub(r"font-size:\s*(\d+)px", lambda m: f"font-size: {round(int(m.group(1)) * fattore)}px", qss)


STILE = stile()