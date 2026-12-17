# Finestra principale: barra di ricerca, lista delle persone e pannello di dettaglio.
from datetime import date

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox, QToolButton,
    QListWidget, QListWidgetItem, QLabel, QSplitter, QFrame, QFormLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
)

from config import COLORI_STATO, FILTRI, GIORNI_PREAVVISO
from database import carica_persone, carica_dettaglio
from pagamenti import etichetta_stagione
from utils import fmt, fmt_importo
from widgets import PopupMenu


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Anagrafica")
        self.resize(1000, 620)

        centrale = QWidget()
        self.setCentralWidget(centrale)
        root = QVBoxLayout(centrale)

        root.addLayout(self._crea_barra())

        split = QSplitter()
        self.lista = QListWidget()
        split.addWidget(self.lista)
        split.addWidget(self._crea_dettaglio())
        split.setSizes([280, 720])
        root.addWidget(split, 1)

        # --- Collegamenti ---
        self.popup = PopupMenu(self)
        self.cerchio.clicked.connect(self.mostra_popup)
        self.ricerca.textChanged.connect(self.aggiorna_lista)
        self.filtro.currentTextChanged.connect(self.aggiorna_lista)
        self.lista.currentItemChanged.connect(self.mostra_dettaglio)

        self.aggiorna_lista()

    # --- Costruzione dell'interfaccia ---
    def _crea_barra(self):
        """Barra in alto: ricerca, filtri, cerchietto."""
        barra = QHBoxLayout()
        self.ricerca = QLineEdit()
        self.ricerca.setPlaceholderText("Cerca per nome o cognome...")
        self.filtro = QComboBox()
        self.filtro.addItems(FILTRI)
        self.cerchio = QToolButton()
        self.cerchio.setFixedSize(32, 32)
        self.cerchio.setCursor(Qt.PointingHandCursor)
        self.cerchio.setStyleSheet(
            "QToolButton { background:#4a7bd0; border:none; border-radius:16px; }"
            "QToolButton:hover { background:#3a68b8; }"
        )
        barra.addWidget(self.ricerca, 1)
        barra.addWidget(self.filtro)
        barra.addWidget(self.cerchio)
        return barra

    def _crea_dettaglio(self):
        """Pannello a destra: dati della persona e sezione pagamenti."""
        self.dettaglio = QFrame()
        self.dettaglio.setFrameShape(QFrame.StyledPanel)
        form = QFormLayout(self.dettaglio)

        # Dati anagrafici e certificato
        self.l_nome = QLabel("-")
        self.l_cognome = QLabel("-")
        self.l_modifica = QLabel("-")
        self.l_scadenza = QLabel("-")
        self.l_stato = QLabel("")
        form.addRow("Nome:", self.l_nome)
        form.addRow("Cognome:", self.l_cognome)
        form.addRow("Ultima modifica:", self.l_modifica)
        form.addRow("Scadenza certificato medico:", self.l_scadenza)
        form.addRow("", self.l_stato)

        # Sezione pagamenti
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        form.addRow(sep)
        self.l_tipo = QLabel("-")
        self.l_pagamento = QLabel("")
        self.l_stagione = QLabel("")
        form.addRow("Abbonamento:", self.l_tipo)
        form.addRow("Pagamenti:", self.l_pagamento)
        form.addRow(self.l_stagione)

        self.tab_bonifici = QTableWidget(0, 5)
        self.tab_bonifici.setHorizontalHeaderLabels(["Quota", "Scadenza", "Bonifico del", "Importo", "Stato"])
        self.tab_bonifici.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tab_bonifici.verticalHeader().setVisible(False)
        self.tab_bonifici.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tab_bonifici.setSelectionMode(QAbstractItemView.NoSelection)
        self.tab_bonifici.setMaximumHeight(140)
        form.addRow(self.tab_bonifici)
        return self.dettaglio

    # --- Azioni ---
    def mostra_popup(self):
        self.popup.adjustSize()
        pos = self.cerchio.mapToGlobal(QPoint(self.cerchio.width() - self.popup.width(), self.cerchio.height() + 4))
        self.popup.move(pos)
        self.popup.show()

    def aggiorna_lista(self):
        self.lista.clear()
        for id_, nome, cognome, _, _, ritardo in carica_persone(self.ricerca.text(), self.filtro.currentText()):
            item = QListWidgetItem(f"{cognome} {nome}")
            item.setData(Qt.UserRole, (id_, nome, cognome))
            if ritardo:
                item.setForeground(QColor("#c0392b"))
                item.setToolTip("Pagamento in ritardo")
            self.lista.addItem(item)
        if self.lista.count():
            self.lista.setCurrentRow(0)
        else:
            self.mostra_dettaglio(None)

    def mostra_dettaglio(self, item, _prev=None):
        if item is None:
            for l in (self.l_nome, self.l_cognome, self.l_modifica, self.l_scadenza):
                l.setText("-")
            self.l_stato.setText("")
            self._svuota_pagamenti()
            return

        id_ = item.data(Qt.UserRole)[0]
        nome, cognome, modifica, scadenza, pag = carica_dettaglio(id_)
        self.l_nome.setText(nome)
        self.l_cognome.setText(cognome)
        self.l_modifica.setText(fmt(modifica))
        self.l_scadenza.setText(fmt(scadenza))
        self._mostra_stato_certificato(scadenza)
        self._mostra_pagamenti(pag)

    def _mostra_stato_certificato(self, scadenza):
        try:
            giorni = (date.fromisoformat(scadenza) - date.today()).days
        except (TypeError, ValueError):
            giorni = None
        if giorni is None:
            self.l_stato.setText("")
        elif giorni < 0:
            self.l_stato.setText("Certificato scaduto")
            self.l_stato.setStyleSheet("color:#c0392b; font-weight:bold;")
        elif giorni <= GIORNI_PREAVVISO:
            self.l_stato.setText(f"In scadenza tra {giorni} giorni")
            self.l_stato.setStyleSheet("color:#d68910; font-weight:bold;")
        else:
            self.l_stato.setText("Certificato valido")
            self.l_stato.setStyleSheet("color:#1e8449; font-weight:bold;")

    def _svuota_pagamenti(self):
        self.l_tipo.setText("-")
        self.l_pagamento.setText("")
        self.l_pagamento.setStyleSheet("")
        self.l_stagione.setText("")
        self.tab_bonifici.setRowCount(0)

    def _mostra_pagamenti(self, pag):
        self._svuota_pagamenti()
        self.l_tipo.setText(pag["tipo"] or "-")
        self.l_pagamento.setText(pag["messaggio"])
        if pag["tipo"] is None:
            colore = "#7f8c8d"
        else:
            colore = "#c0392b" if pag["in_ritardo"] else "#1e8449"
        self.l_pagamento.setStyleSheet(f"color:{colore}; font-weight:bold;")
        if pag["tipo"] is None:
            return

        self.l_stagione.setText(f"Stagione {etichetta_stagione(pag['stagione'])}")
        self.tab_bonifici.setRowCount(len(pag["righe"]))
        for r, (etichetta, scad, bonifico, stato) in enumerate(pag["righe"]):
            data_b = fmt(bonifico[0]) if bonifico else "-"
            importo = fmt_importo(bonifico[1]) if bonifico else "-"
            celle = [etichetta, scad.strftime("%d/%m/%Y"), data_b, importo, stato]
            for c, testo in enumerate(celle):
                cella = QTableWidgetItem(testo)
                if c == 4:
                    cella.setForeground(QColor(COLORI_STATO[stato]))
                self.tab_bonifici.setItem(r, c, cella)