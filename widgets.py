"""Widget riutilizzabili dell'interfaccia."""
import math
from datetime import date

from PySide6.QtCore import Qt, QRect, QRectF, QPointF, QPoint, QSize, QDate, QLocale, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QGuiApplication, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QHBoxLayout, QStyle, QStyledItemDelegate, QWidget, QLineEdit,
    QToolButton, QMenu, QWidgetAction, QCalendarWidget,
)

import config
from database import ErroreDati
from tema import PALETTE
from utils import leggi_data, testo_data

# Dati che la finestra associa a ogni riga della lista (oltre al testo)
RUOLO_CERT = int(Qt.UserRole) + 1        # "scaduto", "in_scadenza" oppure None
RUOLO_DA_PAGARE = int(Qt.UserRole) + 2   # True se c'è un pagamento da fare (pallino pieno)


# --- Icone disegnate a codice (nessun file immagine da distribuire) ---
ICONA_DIMENSIONE = QSize(22, 22)


def _icona(disegna, colore, spessore=2.0):
    """Crea un'icona 18x18 disegnata dalla funzione 'disegna(painter)' (coordinate da 0 a 18)."""
    scala = 4  # disegno a risoluzione multipla della risoluzione, così resta nitido sugli schermi ad alta densità
    pm = QPixmap(18 * scala, 18 * scala)
    pm.setDevicePixelRatio(scala)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(colore), spessore, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    disegna(p)
    p.end()
    return QIcon(pm)


def icona_lente(colore="#6b7690"):
    """Lente di ingrandimento (barra di ricerca)."""
    def disegna(p):
        p.drawEllipse(QRectF(2.5, 2.5, 10, 10))
        p.drawLine(QPointF(10.5, 10.5), QPointF(15.5, 15.5))
    return _icona(disegna, colore)


def icona_piu(colore="#ffffff"):
    """Simbolo + (nuova persona)."""
    def disegna(p):
        p.drawLine(QPointF(9, 3.5), QPointF(9, 14.5))
        p.drawLine(QPointF(3.5, 9), QPointF(14.5, 9))
    return _icona(disegna, colore)


def icona_x(colore="#ffffff"):
    """Piccola x (svuota la ricerca)."""
    def disegna(p):
        p.drawLine(QPointF(5, 5), QPointF(13, 13))
        p.drawLine(QPointF(13, 5), QPointF(5, 13))
    return _icona(disegna, colore, 1.8)


def icona_freccia(su=True, colore="#ffffff"):
    """Freccia verso l'alto (ordine crescente) o verso il basso (decrescente)."""
    def disegna(p):
        if su:
            p.drawLine(QPointF(9, 15), QPointF(9, 3.5))
            p.drawPolyline(QPolygonF([QPointF(4.2, 8.2), QPointF(9, 3.5), QPointF(13.8, 8.2)]))
        else:
            p.drawLine(QPointF(9, 3), QPointF(9, 14.5))
            p.drawPolyline(QPolygonF([QPointF(4.2, 9.8), QPointF(9, 14.5), QPointF(13.8, 9.8)]))
    return _icona(disegna, colore)


def icona_modifica(colore="#4a7bd0"):
    """Taccuino con una penna (modifica un dato)."""
    def disegna(p):
        c = QColor(colore)
        # taccuino con le righe e gli anelli della spirale a sinistra
        p.setPen(QPen(c, 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawRoundedRect(QRectF(3.2, 2.6, 9.6, 12.6), 1.6, 1.6)
        for y in (5.2, 8.2, 11.2):
            p.drawLine(QPointF(1.6, y), QPointF(4.8, y))
        p.drawLine(QPointF(7, 6.6), QPointF(10.6, 6.6))
        p.drawLine(QPointF(7, 9.6), QPointF(9.4, 9.6))
        # penna in diagonale, con la punta in basso a sinistra
        px, py = 8.4, 15.4          # punta
        dx, dy = 0.7071, -0.7071    # direzione della penna
        nx, ny = 0.7071, 0.7071     # perpendicolare

        def punto(lungo, largo):
            return QPointF(px + dx * lungo + nx * largo, py + dy * lungo + ny * largo)

        penna = QPolygonF([punto(0, 0), punto(2.6, 1.5), punto(9.4, 1.5), punto(9.4, -1.5), punto(2.6, -1.5)])
        p.setPen(QPen(QColor("#ffffff"), 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))  # contorno bianco: stacca la penna dal taccuino
        p.setBrush(c)
        p.drawPolygon(penna)
        p.setPen(QPen(c, 1.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolygon(penna)
    return _icona(disegna, colore)


def icona_ingranaggio(colore="#ffffff"):
    """Rotellina dentata (impostazioni)."""
    def disegna(p):
        centro, punti = QPointF(9, 9), []
        for k in range(8):                      # 8 denti
            for angolo, raggio in ((-12, 5.7), (-7, 8.0), (7, 8.0), (12, 5.7)):
                a = math.radians(k * 45 + angolo - 90)
                punti.append(QPointF(centro.x() + raggio * math.cos(a), centro.y() + raggio * math.sin(a)))
        p.drawPolygon(QPolygonF(punti))
        p.drawEllipse(centro, 2.4, 2.4)
    return _icona(disegna, colore, 1.6)


def icona_download(colore="#ffffff"):
    """Freccia che scende dentro un vassoio (scarica un file)."""
    def disegna(p):
        p.drawLine(QPointF(9, 2.5), QPointF(9, 11.5))
        p.drawPolyline(QPolygonF([QPointF(5, 7.8), QPointF(9, 11.8), QPointF(13, 7.8)]))
        p.drawPolyline(QPolygonF([QPointF(3, 11.5), QPointF(3, 15.5), QPointF(15, 15.5), QPointF(15, 11.5)]))
    return _icona(disegna, colore)


def icona_calendario(colore="#4a7bd0"):
    """Calendario (apre la scelta della data)."""
    def disegna(p):
        p.drawRoundedRect(QRectF(2.5, 4, 13, 11.5), 2, 2)
        p.drawLine(QPointF(2.5, 7.8), QPointF(15.5, 7.8))
        p.drawLine(QPointF(6, 2.3), QPointF(6, 5.3))
        p.drawLine(QPointF(12, 2.3), QPointF(12, 5.3))
        for x in (6, 9, 12):
            for y in (10.2, 13):
                p.drawPoint(QPointF(x, y))
    return _icona(disegna, colore, 1.6)


# --- Riga della lista delle persone ---
class DelegatoPersona(QStyledItemDelegate):
    """Disegna ogni persona come un rettangolo arrotondato:
    - rosso chiaro se il certificato è scaduto, giallo chiaro se sta per scadere;
    - subito prima del nome un pallino: vuoto se i pagamenti sono in regola, pieno se c'è qualcosa da pagare."""

    SFONDI = {
        "scaduto": (PALETTE["ROSSO_CHIARO"], PALETTE["BORDO_ROSSO"]),
        "in_scadenza": (PALETTE["GIALLO_CHIARO"], PALETTE["BORDO_GIALLO"]),
    }

    MARGINE = 4          # spazio tra il bordo della cella e il rettangolo
    PAD_SX = 14          # spazio prima del pallino
    DIAMETRO = 14        # ingombro del pallino
    SPAZIO = 10          # spazio tra pallino e nome
    PAD_DX = 14          # spazio dopo il nome
    # Larghezza della riga oltre al testo del nome: serve a calcolare la larghezza minima della lista
    LARGHEZZA_EXTRA = 2 * MARGINE + PAD_SX + DIAMETRO + SPAZIO + PAD_DX

    def sizeHint(self, option, index):
        # larghezza 0: la riga prende tutta la larghezza disponibile della lista, qualunque essa sia
        return QSize(0, round(54 * config.fattore_font()))

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(option.rect).adjusted(self.MARGINE, 3, -self.MARGINE, -3)

        sfondo, bordo = self.SFONDI.get(index.data(RUOLO_CERT), (PALETTE["RIGA"], PALETTE["BORDO_RIGA"]))
        selezionata = bool(option.state & QStyle.State_Selected)
        sopra = bool(option.state & QStyle.State_MouseOver)
        if selezionata:
            penna = QPen(QColor(PALETTE["ACCENTO"]), 2)
        elif sopra:
            penna = QPen(QColor("#9db6e4"), 1.5)
        else:
            penna = QPen(QColor(bordo), 1)
        painter.setPen(penna)
        painter.setBrush(QColor(sfondo))
        painter.drawRoundedRect(rect, 9, 9)

        # pallino prima del nome
        centro = QPointF(rect.left() + self.PAD_SX + self.DIAMETRO / 2, rect.center().y())
        if index.data(RUOLO_DA_PAGARE):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(PALETTE["TESTO"]))
            painter.drawEllipse(centro, 7, 7)
        else:
            painter.setPen(QPen(QColor(PALETTE["TESTO"]), 1.6))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(centro, 6.2, 6.2)

        # nome: sempre dello stesso colore
        font = option.font
        font.setBold(selezionata)
        painter.setFont(font)
        painter.setPen(QColor(PALETTE["TESTO"]))
        area_testo = QRectF(rect.left() + self.PAD_SX + self.DIAMETRO + self.SPAZIO, rect.top(),
                            rect.width() - (self.PAD_SX + self.DIAMETRO + self.SPAZIO + self.PAD_DX), rect.height())
        testo = QFontMetrics(font).elidedText(index.data(Qt.DisplayRole) or "", Qt.ElideRight, int(area_testo.width()))
        painter.drawText(area_testo, int(Qt.AlignVCenter | Qt.AlignLeft), testo)
        painter.restore()


# --- Campo per scrivere una data ---
class CampoData(QWidget):
    """Data da scrivere a mano (gg/mm/aaaa) con un pulsante che apre il calendario.

    Il testo è libero: si può cancellare e riscrivere tutto, oppure scegliere dal calendario.
    Si accettano anche forme abbreviate (15-3-27, 15.03.2027, 15032027). Se la data non è valida
    il campo diventa rosso e valore() solleva ErroreDati."""

    def __init__(self, data=None, parent=None):
        super().__init__(parent)
        if isinstance(data, str):
            try:
                data = date.fromisoformat(data)
            except ValueError:
                data = None
        self.testo = QLineEdit(testo_data(data or date.today()))
        self.testo.setPlaceholderText("gg/mm/aaaa")
        self.testo.textChanged.connect(lambda _: self._segna_errore(False))

        self.btn = QToolButton()
        self.btn.setObjectName("calendario")
        self.btn.setIcon(icona_calendario(PALETTE["ACCENTO"]))
        self.btn.setIconSize(ICONA_DIMENSIONE)
        lato = round(52 * config.fattore_font())
        self.btn.setFixedSize(lato, lato)
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.setToolTip("Scegli dal calendario")
        self.btn.clicked.connect(self._apri_calendario)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        lay.addWidget(self.testo, 1)
        lay.addWidget(self.btn)

    def metti_a_fuoco(self):
        """Mette il cursore nel campo con tutto il testo selezionato: basta scrivere per sostituirlo."""
        QTimer.singleShot(0, lambda: (self.testo.setFocus(), self.testo.selectAll()))

    def valore(self):
        """La data scritta (oggetto date). Se non è valida segna il campo in rosso e solleva ErroreDati."""
        d = leggi_data(self.testo.text())
        if d is None:
            self._segna_errore(True)
            self.testo.setFocus()
            self.testo.selectAll()
            raise ErroreDati("La data non è valida. Scrivila come giorno/mese/anno, per esempio 15/03/2027.")
        return d

    def _segna_errore(self, errore):
        self.testo.setProperty("errore", errore)
        self.testo.style().unpolish(self.testo)
        self.testo.style().polish(self.testo)

    def _apri_calendario(self):
        attuale = leggi_data(self.testo.text()) or date.today()
        menu = QMenu(self)
        menu.setObjectName("menuCalendario")
        cal = QCalendarWidget()
        cal.setLocale(QLocale(QLocale.Italian))
        cal.setFirstDayOfWeek(Qt.Monday)
        cal.setGridVisible(False)
        cal.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        cal.setHorizontalHeaderFormat(QCalendarWidget.ShortDayNames)
        cal.setSelectedDate(QDate(attuale.year, attuale.month, attuale.day))
        schermo = (self.screen() or QGuiApplication.primaryScreen()).availableGeometry()
        margine = 16
        # il calendario si rimpicciolisce solo se lo schermo è davvero piccolo
        cal.setMinimumSize(QSize(min(400, schermo.width() - 2 * margine - 40), min(320, schermo.height() - 2 * margine - 40)))

        def scelta(qd):
            self.testo.setText(testo_data(qd.toPython()))
            menu.close()

        cal.clicked.connect(scelta)
        azione = QWidgetAction(menu)
        azione.setDefaultWidget(cal)
        menu.addAction(azione)

        # Posizione: allineato a destra del pulsante, sotto di esso. Se sotto non c'è posto si apre sopra;
        # in ogni caso resta a distanza dai bordi dello schermo (non resta "attaccato" al bordo in basso).
        misure = menu.sizeHint()
        bottone = QRect(self.btn.mapToGlobal(QPoint(0, 0)), self.btn.size())
        x = bottone.right() - misure.width() + 1
        x = max(schermo.left() + margine, min(x, schermo.right() - misure.width() - margine + 1))
        sotto = bottone.bottom() + 4
        sopra = bottone.top() - 4 - misure.height()
        if sotto + misure.height() + margine <= schermo.bottom():
            y = sotto
        elif sopra >= schermo.top() + margine:
            y = sopra
        else:  # né sopra né sotto: al centro dello schermo
            y = max(schermo.top() + margine, schermo.center().y() - misure.height() // 2)
        menu.exec(QPoint(x, y))