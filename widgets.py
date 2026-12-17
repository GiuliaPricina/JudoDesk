"""Widget riutilizzabili dell'interfaccia."""
from PySide6.QtCore import Qt, QRectF, QPointF, QSize
from PySide6.QtGui import QColor, QFontMetrics, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QFrame, QVBoxLayout, QPushButton, QStyle, QStyledItemDelegate

from tema import PALETTE

# Dati che la finestra associa a ogni riga della lista (oltre al testo)
RUOLO_CERT = int(Qt.UserRole) + 1        # "scaduto", "in_scadenza" oppure None
RUOLO_DA_PAGARE = int(Qt.UserRole) + 2   # True se c'è un pagamento da fare (pallino pieno)


class PopupMenu(QFrame):
    """Piccolo popup sotto il cerchietto, con due pulsanti (per ora senza azione)."""

    def __init__(self, parent=None):
        super().__init__(parent, Qt.Popup)
        self.setObjectName("popup")
        lay = QVBoxLayout(self)
        self.btn1 = QPushButton("Pulsante 1")
        self.btn2 = QPushButton("Pulsante 2")
        lay.addWidget(self.btn1)
        lay.addWidget(self.btn2)


# --- Icone disegnate a codice (nessun file immagine da distribuire) ---
def _icona(disegna, colore, dimensione=18):
    scala = 2  # disegno al doppio della risoluzione, così resta nitido sugli schermi ad alta densità
    pm = QPixmap(dimensione * scala, dimensione * scala)
    pm.setDevicePixelRatio(scala)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(colore), 2.0, Qt.SolidLine, Qt.RoundCap))
    disegna(p)
    p.end()
    return QIcon(pm)


def icona_lente(colore="#6b7690"):
    """Lente di ingrandimento (per la barra di ricerca)."""
    def disegna(p):
        p.drawEllipse(QRectF(2.5, 2.5, 10, 10))
        p.drawLine(QPointF(10.5, 10.5), QPointF(15.5, 15.5))
    return _icona(disegna, colore)


def icona_piu(colore="#ffffff"):
    """Simbolo + (per il pulsante nuova persona)."""
    def disegna(p):
        p.drawLine(QPointF(9, 3.5), QPointF(9, 14.5))
        p.drawLine(QPointF(3.5, 9), QPointF(14.5, 9))
    return _icona(disegna, colore)


ICONA_DIMENSIONE = QSize(18, 18)


# --- Riga della lista delle persone ---
class DelegatoPersona(QStyledItemDelegate):
    """Disegna ogni persona come un rettangolo arrotondato:
    - rosso chiaro se il certificato è scaduto, giallo chiaro se sta per scadere;
    - a destra un pallino: vuoto se i pagamenti sono in regola, pieno se c'è qualcosa da pagare."""

    SFONDI = {
        "scaduto": (PALETTE["ROSSO_CHIARO"], PALETTE["BORDO_ROSSO"]),
        "in_scadenza": (PALETTE["GIALLO_CHIARO"], PALETTE["BORDO_GIALLO"]),
    }

    def sizeHint(self, option, index):
        return QSize(option.rect.width(), 46)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(option.rect).adjusted(4, 3, -4, -3)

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

        # nome: sempre dello stesso colore
        font = option.font
        font.setBold(selezionata)
        painter.setFont(font)
        painter.setPen(QColor(PALETTE["TESTO"]))
        area_testo = rect.adjusted(14, 0, -38, 0)
        testo = QFontMetrics(font).elidedText(index.data(Qt.DisplayRole) or "", Qt.ElideRight, int(area_testo.width()))
        painter.drawText(area_testo, int(Qt.AlignVCenter | Qt.AlignLeft), testo)

        # pallino a destra
        centro = QPointF(rect.right() - 20, rect.center().y())
        if index.data(RUOLO_DA_PAGARE):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(PALETTE["TESTO"]))
            painter.drawEllipse(centro, 6, 6)
        else:
            painter.setPen(QPen(QColor(PALETTE["TESTO"]), 1.6))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(centro, 5.2, 5.2)
        painter.restore()